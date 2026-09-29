from pathlib import Path
import cv2


class FaceDetector:
    """Haar cascade detects face regions; it does not identify people."""
    def __init__(self) -> None:
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        self.cascade = cv2.CascadeClassifier(str(cascade_path))

    def detect(self, image) -> list[tuple[int, int, int, int]]:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return [tuple(map(int, box)) for box in self.cascade.detectMultiScale(gray, 1.1, 5, minSize=(35, 35))]
