"""Experimental face identification for the opt-in local recognition test."""
from pathlib import Path

import cv2


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


class FaceRecognizer:
    """Match detected faces against images grouped by person name.

    This module requires the optional ``face_recognition`` package. It is kept
    separate from the assistive vision pipeline, which only detects faces.
    """

    def __init__(
        self,
        database_path: str | Path = "data/faces",
        threshold: float = 0.50,
        min_margin: float = 0.05,
    ) -> None:
        try:
            import face_recognition
        except ImportError as exc:
            raise RuntimeError(
                "Reconhecimento facial requer a dependência opcional. "
                "Instale-a com: python -m pip install -r requirements-face-recognition.txt"
            ) from exc

        if not 0 <= threshold <= 1:
            raise ValueError("threshold deve estar entre 0 e 1.")
        if min_margin < 0:
            raise ValueError("min_margin não pode ser negativo.")

        self._face_recognition = face_recognition
        self.database_path = Path(database_path)
        self.threshold = threshold
        self.min_margin = min_margin
        self.encodings = []
        self.names = []
        self.load_database()

    def load_database(self) -> None:
        """Load valid single-face reference images from person subdirectories."""
        if not self.database_path.is_dir():
            raise FileNotFoundError(f"Banco de rostos não encontrado: {self.database_path}")

        for person_dir in sorted(self.database_path.iterdir()):
            if not person_dir.is_dir():
                continue
            for image_path in sorted(person_dir.iterdir()):
                if image_path.suffix.lower() not in IMAGE_EXTENSIONS:
                    continue

                image = cv2.imread(str(image_path))
                if image is None:
                    print(f"[AVISO] Imagem inválida: {image_path}")
                    continue

                rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                locations = self._face_recognition.face_locations(rgb)
                if len(locations) != 1:
                    print(
                        f"[AVISO] Esperado 1 rosto, encontrados {len(locations)}: {image_path}"
                    )
                    continue

                encodings = self._face_recognition.face_encodings(
                    rgb, known_face_locations=locations
                )
                if not encodings:
                    print(f"[AVISO] Não foi possível codificar: {image_path}")
                    continue

                self.encodings.append(encodings[0])
                self.names.append(person_dir.name)
                print(f"[CADASTRO] {person_dir.name}: {image_path.name}")

        print(f"\nTotal de referências faciais carregadas: {len(self.encodings)}")
        if not self.encodings:
            raise RuntimeError("Nenhuma referência facial válida foi carregada.")

    def recognize(self, image) -> list[dict]:
        """Return identity candidates and boxes for a BGR OpenCV image."""
        if image is None or image.size == 0:
            raise ValueError("O quadro recebido está vazio.")

        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        locations = self._face_recognition.face_locations(rgb)
        encodings = self._face_recognition.face_encodings(
            rgb, known_face_locations=locations
        )
        results = []

        for (top, right, bottom, left), encoding in zip(locations, encodings):
            person_distances = {}
            distances = self._face_recognition.face_distance(self.encodings, encoding)
            for person_name, distance in zip(self.names, distances):
                distance = float(distance)
                person_distances[person_name] = min(
                    distance, person_distances.get(person_name, float("inf"))
                )

            ranking = sorted(person_distances.items(), key=lambda item: item[1])
            name, distance = "Desconhecido", None
            if ranking:
                candidate, best_distance = ranking[0]
                next_distance = ranking[1][1] if len(ranking) > 1 else float("inf")
                distance = best_distance
                if (
                    best_distance <= self.threshold
                    and next_distance - best_distance >= self.min_margin
                ):
                    name = candidate

            results.append(
                {"name": name, "box": (left, top, right, bottom), "distance": distance}
            )
        return results
