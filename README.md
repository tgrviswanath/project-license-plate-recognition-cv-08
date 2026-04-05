# Project CV-08 - License Plate Recognition

Microservice CV system that detects vehicles with YOLOv8, finds plate regions with OpenCV contours, and reads plate text with Tesseract OCR — a 3-stage pipeline.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  FRONTEND  (React - Port 3000)                              │
│  axios POST /api/v1/lpr                                     │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP JSON
┌──────────────────────▼──────────────────────────────────────┐
│  BACKEND  (FastAPI - Port 8000)                             │
│  httpx POST /api/v1/cv/lpr  →  calls cv-service             │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP JSON
┌──────────────────────▼──────────────────────────────────────┐
│  CV SERVICE  (FastAPI - Port 8001)                          │
│  Stage 1: YOLOv8 vehicle detection                          │
│  Stage 2: OpenCV contour → plate region crop                │
│  Stage 3: Tesseract OCR → plate text                        │
│  Returns { vehicles[], plates[], annotated_image }          │
└─────────────────────────────────────────────────────────────┘
```

---

## 3-Stage Pipeline

```
Stage 1: YOLOv8 detects vehicles (car, truck, bus, motorcycle)
    ↓
Stage 2: OpenCV Canny edges → contour detection → find rectangular plate regions
    ↓
Stage 3: Upscale crop → denoise → Otsu threshold → Tesseract OCR
    ↓
Return: vehicles[] + plates[] + annotated_image (base64)
```

---

## Tech Stack

| Layer | Tools |
|-------|-------|
| Frontend | React, MUI |
| Backend | FastAPI, httpx |
| CV | YOLOv8, OpenCV, Tesseract OCR, Pillow |
| Pipeline | 3-stage: detect → locate → read |
| Deployment | Docker, docker-compose |

---

## Prerequisites

- Python 3.12+
- Node.js — run `nvs use 20.14.0` before starting the frontend
- **Tesseract OCR** must be installed:

```bash
# Windows: https://github.com/UB-Mannheim/tesseract/wiki
# Ubuntu:  sudo apt-get install tesseract-ocr
# macOS:   brew install tesseract
```

---

## Local Run

### Step 1 — Start CV Service (Terminal 1)

```bash
cd cv-service
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
# YOLOv8 model auto-downloaded on first request
```

Verify: http://localhost:8001/health → `{"status":"ok"}`

### Step 2 — Start Backend (Terminal 2)

```bash
cd backend
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Step 3 — Start Frontend (Terminal 3)

```bash
cd frontend
npm install && npm start
```

Opens at: http://localhost:3000

---

## Environment Files

### `backend/.env`

```
APP_NAME=License Plate Recognition API
APP_VERSION=1.0.0
ALLOWED_ORIGINS=["http://localhost:3000"]
CV_SERVICE_URL=http://localhost:8001
```

### `frontend/.env`

```
REACT_APP_API_URL=http://localhost:8000
```

---

## Docker Run

```bash
docker-compose up --build
# Tesseract installed automatically in Docker image
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API docs | http://localhost:8000/docs |
| CV Service docs | http://localhost:8001/docs |

---

## Run Tests

```bash
cd cv-service && venv\Scripts\activate
pytest ../tests/cv-service/ -v

cd backend && venv\Scripts\activate
pytest ../tests/backend/ -v
```

---

## Project Structure

```
project-license-plate-recognition-cv-08/
├── frontend/                    ← React (Port 3000)
├── backend/                     ← FastAPI (Port 8000)
├── cv-service/                  ← FastAPI CV (Port 8001)
│   └── app/
│       ├── api/routes.py
│       ├── core/detector.py     ← Stage 1: YOLOv8 vehicle detection
│       ├── core/locator.py      ← Stage 2: OpenCV plate region
│       ├── core/reader.py       ← Stage 3: Tesseract OCR
│       └── main.py
├── samples/
├── tests/
├── docker/
└── docker-compose.yml
```

---

## API Reference

```
POST /api/v1/lpr
Body:     { "image": "<base64>" }
Response: {
  "vehicles": [{ "type": "car", "confidence": 94.2, "bounding_box": {...} }],
  "plates": [{ "text": "AB12 CDE", "crop": "<base64>", "confidence": 87.5 }],
  "annotated_image": "<base64>"
}
```

---

## Dataset

Use vehicle photos with visible license plates.
Try OpenALPR benchmark dataset or vehicle images from Kaggle.
