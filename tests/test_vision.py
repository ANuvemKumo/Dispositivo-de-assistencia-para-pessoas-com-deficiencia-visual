import numpy as np
import pytest
from backend.vision.image_processor import decode_image
from backend.vision.color_detector import dominant_colors


def test_decode_rejects_invalid_bytes():
    with pytest.raises(ValueError):
        decode_image(b"not an image")


def test_color_detector_finds_red():
    image = np.zeros((80, 80, 3), dtype=np.uint8)
    image[:, :] = (0, 0, 255)
    assert "vermelho" in dominant_colors(image)
