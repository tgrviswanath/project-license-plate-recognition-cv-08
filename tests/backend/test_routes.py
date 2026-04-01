from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from app.main import app

client = TestClient(app)

MOCK_RESULT = {
    "vehicle_count": 1,
    "plate_count": 1,
    "vehicles": [{"label": "car", "box": [50, 100, 400, 350], "conf": 88.5}],
    "plates": [{
        "vehicle_label": "car",
        "plate_text": "ABC123",
        "raw_text": "ABC 123",
        "ocr_confidence": 82,
        "plate_x": 150, "plate_y": 280,
        "plate_width": 180, "plate_height": 50,
        "plate_crop": "base64string",
    }],
    "image_width": 640, "image_height": 480,
    "annotated_image": "base64string",
}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200


@patch("app.core.service.recognize_plate", new_callable=AsyncMock, return_value=MOCK_RESULT)
def test_recognize_endpoint(mock_rec):
    r = client.post("/api/v1/recognize",
        files={"file": ("test.jpg", b"fake", "image/jpeg")})
    assert r.status_code == 200
    data = r.json()
    assert data["vehicle_count"] == 1
    assert data["plate_count"] == 1
    assert data["plates"][0]["plate_text"] == "ABC123"
