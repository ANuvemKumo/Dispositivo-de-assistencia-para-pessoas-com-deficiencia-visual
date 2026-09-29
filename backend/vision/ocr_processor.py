import logging
import re
import cv2
import pytesseract

from backend.config import OCR_LANGUAGE

log = logging.getLogger(__name__)


def recognize_text(image) -> list[str]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    try:
        raw = pytesseract.image_to_string(gray, lang=OCR_LANGUAGE, config="--psm 6")
    except (pytesseract.TesseractNotFoundError, pytesseract.TesseractError) as exc:
        log.warning("OCR indisponível: %s", exc)
        return []
    lines = [re.sub(r"\s+", " ", line).strip() for line in raw.splitlines()]
    return list(dict.fromkeys(line for line in lines if len(line) > 1))
