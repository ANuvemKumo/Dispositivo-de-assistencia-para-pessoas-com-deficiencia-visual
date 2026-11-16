"""Upload local data/faces/<person>/* reference images to the R2 faces bucket."""
import argparse
from pathlib import Path


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    from dotenv import load_dotenv

    load_dotenv(project_root / ".env")
    from backend.services.face_database import upload_local_face_database

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, default=project_root / "data" / "faces",
        help="Diretório local com uma subpasta por pessoa.",
    )
    args = parser.parse_args()
    count = upload_local_face_database(args.source)
    print(f"{count} foto(s) enviada(s) para o bucket R2 faces.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
