import cv2
from backend.vision.face_detector import FaceDetector
from backend.vision.color_detector import dominant_colors
from backend.vision.ocr_processor import recognize_text

_face_detector = FaceDetector()
_person_detector = cv2.HOGDescriptor()
_person_detector.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def analyze(image):
    faces = _face_detector.detect(image)
    person_boxes, _ = _person_detector.detectMultiScale(image, winStride=(8, 8), padding=(8, 8), scale=1.05)
    texts = recognize_text(image)
    colors = dominant_colors(image)
    processed = image.copy()
    for x, y, w, h in faces:
        cv2.rectangle(processed, (x, y), (x+w, y+h), (0, 190, 110), 2)
        cv2.putText(processed, "Rosto", (x, max(y-8, 16)), cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 190, 110), 2)
    for x, y, w, h in person_boxes:
        cv2.rectangle(processed, (int(x), int(y)), (int(x+w), int(y+h)), (40, 120, 230), 2)
        cv2.putText(processed, "Pessoa", (int(x), max(int(y)-8, 16)), cv2.FONT_HERSHEY_SIMPLEX, .55, (40, 120, 230), 2)
    people = len(person_boxes)
    parts = []
    if people: parts.append(f"{people} pessoa(s) detectada(s)")
    if texts: parts.append("Texto identificado: " + ". ".join(texts))
    if colors: parts.append("Cores predominantes: " + ", ".join(colors))
    return {"people_detected": people, "faces_detected": len(faces), "colors": colors,
            "text_detected": texts, "message": ". ".join(parts) or "Nenhum texto ou rosto detectado."}, processed
