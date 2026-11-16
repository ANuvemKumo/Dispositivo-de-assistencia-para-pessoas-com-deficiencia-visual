"""R2 transfer helpers for the face gallery stored as person folders."""
from pathlib import Path, PurePosixPath
import mimetypes

from backend.config import (
    R2_ACCESS_KEY_ID,
    R2_BUCKET,
    R2_CONFIGURED,
    R2_ENDPOINT_URL,
    R2_FACES_PREFIX,
    R2_SECRET_ACCESS_KEY,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def r2_client():
    if not R2_CONFIGURED:
        raise RuntimeError("As credenciais do Cloudflare R2 não estão configuradas.")
    import boto3

    return boto3.client(
        "s3",
        endpoint_url=R2_ENDPOINT_URL,
        aws_access_key_id=R2_ACCESS_KEY_ID,
        aws_secret_access_key=R2_SECRET_ACCESS_KEY,
        region_name="auto",
    )


def sync_face_database(destination: Path) -> int:
    """Fetch ``person/image.ext`` objects from the private R2 gallery."""
    import shutil

    client = r2_client()
    keys: list[tuple[str, PurePosixPath]] = []
    continuation = None
    while True:
        args = {"Bucket": R2_BUCKET, "Prefix": R2_FACES_PREFIX}
        if continuation:
            args["ContinuationToken"] = continuation
        page = client.list_objects_v2(**args)
        for item in page.get("Contents", []):
            relative = PurePosixPath(item["Key"][len(R2_FACES_PREFIX):])
            if (len(relative.parts) == 2 and relative.parts[0] not in {"", ".", ".."}
                    and relative.parts[1] not in {".", ".."}
                    and relative.suffix.lower() in IMAGE_EXTENSIONS):
                keys.append((item["Key"], relative))
        if not page.get("IsTruncated"):
            break
        continuation = page["NextContinuationToken"]

    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True, exist_ok=True)
    for key, relative in keys:
        output = destination.joinpath(*relative.parts)
        output.parent.mkdir(parents=True, exist_ok=True)
        response = client.get_object(Bucket=R2_BUCKET, Key=key)
        output.write_bytes(response["Body"].read())
    if not keys:
        raise RuntimeError(f"Nenhuma foto válida encontrada no bucket {R2_BUCKET!r}.")
    return len(keys)


def upload_local_face_database(source: Path) -> int:
    """Upload ``data/faces/person/image.ext`` to matching R2 object keys."""
    client = r2_client()
    if not source.is_dir():
        raise FileNotFoundError(f"Diretório do banco facial não encontrado: {source}")

    uploaded = 0
    for image in sorted(source.rglob("*")):
        if not image.is_file() or image.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        relative = image.relative_to(source)
        if len(relative.parts) != 2 or relative.parts[0] in {"", ".", ".."}:
            continue
        key = f"{R2_FACES_PREFIX}{relative.as_posix()}"
        content_type = mimetypes.guess_type(image.name)[0] or "application/octet-stream"
        client.upload_file(str(image), R2_BUCKET, key, ExtraArgs={"ContentType": content_type})
        uploaded += 1
    if not uploaded:
        raise RuntimeError(f"Nenhuma foto encontrada em {source}; use uma pasta por pessoa.")
    return uploaded
