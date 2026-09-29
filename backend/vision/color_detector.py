import cv2
import numpy as np

_NAMES = [("vermelho", 0), ("laranja", 15), ("amarelo", 30), ("verde", 60),
          ("ciano", 90), ("azul", 110), ("roxo", 140), ("magenta", 165)]


def dominant_colors(image, limit: int = 3) -> list[str]:
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    pixels = hsv.reshape(-1, 3)
    sample = pixels[::max(1, len(pixels) // 30000)]
    saturation, value = sample[:, 1], sample[:, 2]
    labels = []
    for h, s, v in zip(sample[:, 0], saturation, value):
        if v < 45: name = "preto"
        elif s < 35 and v > 205: name = "branco"
        elif s < 35: name = "cinza"
        elif 5 <= h <= 22 and v < 175: name = "marrom"
        else: name = min(_NAMES, key=lambda item: min(abs(int(h)-item[1]), 180-abs(int(h)-item[1])))[0]
        labels.append(name)
    counts = sorted(set(labels), key=lambda color: (-labels.count(color), color))
    return counts[:limit]
