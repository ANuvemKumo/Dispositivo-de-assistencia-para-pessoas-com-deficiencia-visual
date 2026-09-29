import io
import numpy as np
import cv2
from fastapi.testclient import TestClient
from backend.main import app


def test_invalid_upload_rejected():
    with TestClient(app) as client:
        response = client.post("/api/frame", files={"file": ("bad.jpg", b"not jpeg", "image/jpeg")})
    assert response.status_code == 400


def test_health():
    with TestClient(app) as client:
        assert client.get("/api/health").json()["status"] == "ok"
