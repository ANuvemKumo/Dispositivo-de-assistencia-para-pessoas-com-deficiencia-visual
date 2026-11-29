import logging
import re
import threading
from functools import lru_cache
import cv2
import pytesseract

from backend.config import OCR_LANGUAGE

log = logging.getLogger(__name__)
_WORD_PATTERN = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*", re.UNICODE)
_SHORT_WORDS = {
    "a", "à", "ao", "aos", "as", "às", "dá", "das", "de", "do", "dos",
    "e", "é", "em", "eu", "já", "lhe", "me", "na", "nas", "nem", "no",
    "nos", "o", "os", "ou", "se", "só", "te", "tu", "um", "uns",
}
_ACRONYMS = {"ANS", "CEP", "CNH", "CPF", "INSS", "NASA", "ONU", "RG", "SUS", "USB"}
_spell_checker = None
_spell_checker_lock = threading.Lock()


def _portuguese_spell_checker():
    global _spell_checker
    if _spell_checker is None:
        with _spell_checker_lock:
            if _spell_checker is None:
                from spellchecker import SpellChecker

                _spell_checker = SpellChecker(language="pt", distance=1)
    return _spell_checker


@lru_cache(maxsize=128)
def _filter_portuguese_lines(lines: tuple[str, ...]) -> tuple[str, ...]:
    checker = _portuguese_spell_checker()
    filtered = []
    for line in lines:
        accepted = []
        for token in _WORD_PATTERN.findall(line):
            normalized = token.casefold()
            parts = re.split(r"[-'’]", normalized)
            if len(normalized) <= 2:
                valid = normalized in _SHORT_WORDS
            elif token.upper() in _ACRONYMS:
                valid = True
            else:
                valid = all(part in checker for part in parts)
            if valid:
                accepted.append(token)
        if accepted:
            filtered.append(" ".join(accepted))
    return tuple(dict.fromkeys(filtered))


def filter_portuguese_text(lines: list[str]) -> list[str]:
    """Keep OCR lines containing recognized Portuguese words, dropping OCR noise."""
    return list(_filter_portuguese_lines(tuple(lines)))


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
