"""Run the experimental face recognition check on an image or ESP32 API frame."""
import argparse
import os
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import cv2

from backend.config import ROOT
from backend.vision.face_recognizer import FaceRecognizer
from backend.vision.image_processor import decode_image


DEFAULT_API_URL = os.getenv(
    "VISION_FRAME_URL", "http://127.0.0.1:8000/api/frame/latest"
)
DEFAULT_DATABASE = ROOT / "data" / "faces"


def annotate(frame, results):
    for result in results:
        left, top, right, bottom = result["box"]
        name = result["name"]
        distance = result["distance"]
        color = (0, 0, 255) if name == "Desconhecido" else (0, 200, 0)
        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
        label = name if distance is None else f"{name} ({distance:.2f})"
        cv2.putText(
            frame, label, (left, max(top - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2,
        )
    return frame


def read_latest_frame(url: str):
    request = Request(url, headers={"Cache-Control": "no-cache"})
    with urlopen(request, timeout=5) as response:
        return decode_image(response.read())


def report(results) -> None:
    if not results:
        print("Nenhum rosto detectado.")
        return
    for result in results:
        distance = result["distance"]
        suffix = f" (distância {distance:.3f})" if distance is not None else ""
        print(f"{result['name']}{suffix}")


def run_image(recognizer: FaceRecognizer, image_path: Path, display: bool) -> int:
    try:
        frame = decode_image(image_path.read_bytes())
    except (OSError, ValueError) as exc:
        print(f"Não foi possível abrir a imagem {image_path}: {exc}")
        return 1

    results = recognizer.recognize(frame)
    report(results)
    if display:
        cv2.imshow("Teste de reconhecimento facial", annotate(frame, results))
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    return 0


def run_api(recognizer: FaceRecognizer, url: str, interval: float, display: bool) -> int:
    print(f"[INFO] Aguardando quadros em {url}")
    print("[INFO] Pressione Q para encerrar." if display else "[INFO] Pressione Ctrl+C para encerrar.")
    try:
        while True:
            try:
                frame = read_latest_frame(url)
            except HTTPError as exc:
                if exc.code == 404:
                    print("[INFO] Aguardando o primeiro quadro enviado pela ESP32...", end="\r")
                else:
                    print(f"[AVISO] API respondeu HTTP {exc.code}.")
                time.sleep(interval)
                continue
            except (URLError, TimeoutError, ValueError, cv2.error) as exc:
                print(f"[AVISO] Não foi possível receber quadro: {exc}")
                time.sleep(interval)
                continue

            results = recognizer.recognize(frame)
            report(results)
            if display:
                cv2.imshow("ESP32 - Teste de reconhecimento facial", annotate(frame, results))
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            time.sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        if display:
            cv2.destroyAllWindows()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Teste experimental de reconhecimento facial por imagens cadastradas."
    )
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--image", type=Path, help="Analisa uma imagem local em vez da ESP32.")
    parser.add_argument("--api-url", default=DEFAULT_API_URL,
                        help="URL do último quadro da API (padrão: %(default)s).")
    parser.add_argument("--interval", type=float, default=1.0,
                        help="Intervalo de leitura da API em segundos.")
    parser.add_argument("--display", action="store_true",
                        help="Exibe a janela OpenCV; requer ambiente gráfico acessível.")
    args = parser.parse_args()
    if args.interval <= 0:
        parser.error("--interval precisa ser maior que zero.")

    try:
        recognizer = FaceRecognizer(args.database)
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        parser.error(str(exc))

    if args.image:
        return run_image(recognizer, args.image, args.display)
    return run_api(recognizer, args.api_url, args.interval, args.display)


if __name__ == "__main__":
    raise SystemExit(main())
