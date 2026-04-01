from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import io
from app.main import app

client = TestClient(app)


def _sample_image() -> bytes:
    img = Image.new("RGB", (640, 480), color=(100, 120, 140))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@patch("app.core.detector._get_model")
@patch("pytesseract.image_to_string", return_value="ABC123")
@patch("pytesseract.image_to_data", return_value={"text": ["ABC123"], "conf": ["85"]})
def test_recognize(mock_data, mock_str, mock_model):
    mock_m = MagicMock()
    mock_result = MagicMock()
    mock_result.boxes = []
    mock_m.return_value = [mock_result]
    mock_m.names = {2: "car"}
    mock_model.return_value = mock_m

    r = client.post("/api/v1/cv/recognize",
        files={"file": ("test.jpg", _sample_image(), "image/jpeg")})
    assert r.status_code == 200
    data = r.json()
    assert "vehicle_count" in data
    assert "plate_count" in data
    assert "annotated_image" in data
    assert "plates" in data


def test_unsupported_format():
    r = client.post("/api/v1/cv/recognize",
        files={"file": ("test.gif", b"GIF89a", "image/gif")})
    assert r.status_code == 400


def test_empty_file():
    r = client.post("/api/v1/cv/recognize",
        files={"file": ("test.jpg", b"", "image/jpeg")})
    assert r.status_code == 400
