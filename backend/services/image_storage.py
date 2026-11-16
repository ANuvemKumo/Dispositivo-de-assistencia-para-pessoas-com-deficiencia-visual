"""Image persistence, using Cloudflare R2 when configured and local disk otherwise."""
from datetime import datetime, timezone
from functools import lru_cache

from backend.config import IMAGE_DIR, IMAGE_STORAGE_MODE, R2_ACCESS_KEY_ID, R2_CONFIGURED, R2_ENDPOINT_URL, R2_IMAGE_BUCKET, R2_SECRET_ACCESS_KEY


@lru_cache(maxsize=1)
def _client():
    if not is_remote():
        return None
    import boto3

    return boto3.client(
        "s3", endpoint_url=R2_ENDPOINT_URL,
        aws_access_key_id=R2_ACCESS_KEY_ID,
        aws_secret_access_key=R2_SECRET_ACCESS_KEY,
        region_name="auto",
    )


def is_remote() -> bool:
    return IMAGE_STORAGE_MODE == "r2" or (
        IMAGE_STORAGE_MODE == "auto" and R2_CONFIGURED and bool(R2_IMAGE_BUCKET)
    )


def save_image(name: str, data: bytes, content_type: str = "image/jpeg") -> str:
    """Persist image bytes and return the storage key/path for the history record."""
    client = _client()
    if client:
        client.put_object(Bucket=R2_IMAGE_BUCKET, Key=name, Body=data, ContentType=content_type)
        return name
    path = IMAGE_DIR / name
    path.write_bytes(data)
    return str(path)


def read_image(name: str) -> bytes:
    client = _client()
    if client:
        return client.get_object(Bucket=R2_IMAGE_BUCKET, Key=name)["Body"].read()
    return (IMAGE_DIR / name).read_bytes()


def prune_images_before(cutoff: datetime) -> None:
    """Apply the same startup retention policy to objects stored in R2."""
    client = _client()
    if not client:
        return
    continuation = None
    while True:
        args = {"Bucket": R2_IMAGE_BUCKET}
        if continuation:
            args["ContinuationToken"] = continuation
        page = client.list_objects_v2(**args)
        expired = [
            {"Key": item["Key"]} for item in page.get("Contents", [])
            if item["LastModified"].astimezone(timezone.utc) < cutoff
        ]
        if expired:
            client.delete_objects(Bucket=R2_IMAGE_BUCKET, Delete={"Objects": expired, "Quiet": True})
        if not page.get("IsTruncated"):
            break
        continuation = page["NextContinuationToken"]
