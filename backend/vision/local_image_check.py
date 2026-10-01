"""Run the vision pipeline on local images and print a human-readable report."""
import argparse
import logging
from pathlib import Path
import cv2

from backend.config import IMAGE_DIR
from backend.services.analysis_service import analyze
from backend.vision.image_processor import decode_image

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def check_directory(directory: Path) -> int:
    if not directory.is_dir():
        print(f"Pasta não encontrada: {directory}")
        return 2

    images = sorted(
        path for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )
    if not images:
        print(f"Nenhuma imagem encontrada em: {directory}")
        print("Adicione arquivos JPG, PNG, WebP ou BMP e execute novamente.")
        return 1

    print(f"Analisando {len(images)} imagem(ns) em {directory}\n")
    failed = 0
    for path in images:
        print(f"Imagem: {path.name}")
        try:
            image = decode_image(path.read_bytes())
            result, _processed = analyze(image)
            face_count = result["faces_detected"]
            print(f"  Rostos: {'sim' if face_count else 'não'} ({face_count})")
            colors = result["colors"]
            print(f"  Cor predominante: {colors[0] if colors else 'não identificada'}")
            texts = result["text_detected"]
            if texts:
                print("  Texto encontrado:")
                for text in texts:
                    print(f"    - {text}")
            else:
                print("  Texto encontrado: nenhum")
        except (OSError, ValueError, cv2.error) as exc:
            failed += 1
            logging.exception("Falha ao analisar %s", path)
            print(f"  Erro: não foi possível analisar a imagem ({exc})")
        print()

    print(f"Concluído: {len(images) - failed} analisada(s), {failed} com erro.")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Analisa imagens locais e mostra rostos, cor e OCR no terminal."
    )
    parser.add_argument(
        "pasta", nargs="?", type=Path,
        default=IMAGE_DIR / "test",
        help="Pasta de imagens (padrão: data/images/test)",
    )
    args = parser.parse_args()
    return check_directory(args.pasta)


if __name__ == "__main__":
    raise SystemExit(main())
