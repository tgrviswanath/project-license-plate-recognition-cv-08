# Project 08 - License Plate Recognition (CV)

Detect vehicles with YOLOv8, find plate regions with OpenCV contours, and read plate text with Tesseract OCR.

## Architecture

```
Frontend :3000  →  Backend :8000  →  CV Service :8001
  React/MUI        FastAPI/httpx      FastAPI/YOLOv8+OpenCV+Tesseract
```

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

## What's Different from Projects 01-07

| | P06 (Object Detection) | P07 (Pose) | P08 (LPR) |
|---|---|---|---|
| Models | YOLOv8 | MediaPipe | YOLOv8 + OpenCV + Tesseract |
| Pipeline | Single stage | Single stage | 3-stage pipeline |
| Output | Object boxes | Keypoints | Plate text + crop |
| New concept | YOLO | Skeleton | Multi-model pipeline |

## Prerequisites — Install Tesseract

```bash
# Windows: https://github.com/UB-Mannheim/tesseract/wiki
# Ubuntu: sudo apt-get install tesseract-ocr
# macOS: brew install tesseract
```

## Local Run

```bash
# Terminal 1 - CV Service
cd cv-service && python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001

# Terminal 2 - Backend
cd backend && python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 3 - Frontend
cd frontend && npm install && npm start
```

## Docker

```bash
docker-compose up --build
# Tesseract installed automatically in Docker image
```

## Dataset
Use vehicle photos with visible license plates.
Try OpenALPR benchmark dataset or vehicle images from Kaggle.
