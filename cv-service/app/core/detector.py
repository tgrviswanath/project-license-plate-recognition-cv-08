"""
License Plate Recognition pipeline.
Stage 1: YOLOv8 detects vehicles (car, truck, bus, motorcycle)
Stage 2: For each vehicle, crop region and find plate-like contours via OpenCV
Stage 3: Tesseract OCR reads plate text from each candidate region
"""
import cv2
import numpy as np
from PIL import Image
import io
import base64
from app.core.config import settings
from app.core.ocr import extract_text

_model = None
VEHICLE_CLASSES = {"car", "truck", "bus", "motorcycle"}


def _get_model():
    global _model
    if _model is None:
        try:
            from ultralytics import YOLO
            _model = YOLO(settings.YOLO_MODEL)
        except Exception as e:
            raise FileNotFoundError(f"License plate detection model unavailable: {e}")
    return _model


def _load_image(image_bytes: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    w, h = img.size
    if max(w, h) > settings.MAX_IMAGE_SIZE:
        scale = settings.MAX_IMAGE_SIZE / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def _to_base64(img: np.ndarray) -> str:
    _, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(buf).decode("utf-8")


def _find_plate_contours(vehicle_crop: np.ndarray) -> list[np.ndarray]:
    """Find rectangular plate-like contours within a vehicle crop."""
    gray = cv2.cvtColor(vehicle_crop, cv2.COLOR_BGR2GRAY)
    blur = cv2.bilateralFilter(gray, 11, 17, 17)
    edges = cv2.Canny(blur, 30, 200)
    contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]

    plates = []
    for c in contours:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.018 * peri, True)
        if len(approx) == 4:
            x, y, w, h = cv2.boundingRect(approx)
            aspect = w / (h + 1e-7)
            if 2.0 <= aspect <= 6.0 and w > 60 and h > 15:
                plates.append((x, y, w, h))
    return plates


def detect(image_bytes: bytes) -> dict:
    model = _get_model()
    img = _load_image(image_bytes)
    h, w = img.shape[:2]
    annotated = img.copy()

    # Stage 1: detect vehicles
    results = model(img, conf=settings.VEHICLE_CONF, verbose=False)[0]
    vehicles = []
    for box in results.boxes:
        label = model.names[int(box.cls[0])]
        if label in VEHICLE_CLASSES:
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            vehicles.append({"label": label, "box": (x1, y1, x2, y2),
                              "conf": round(float(box.conf[0]) * 100, 1)})

    plates_found = []

    for v in vehicles:
        x1, y1, x2, y2 = v["box"]
        # Draw vehicle box
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(annotated, f"{v['label']} {v['conf']}%",
                    (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)

        # Stage 2: find plate contours in vehicle region
        vehicle_crop = img[y1:y2, x1:x2]
        if vehicle_crop.size == 0:
            continue

        plate_rects = _find_plate_contours(vehicle_crop)

        for px, py, pw, ph in plate_rects[:2]:  # max 2 plates per vehicle
            # Absolute coords
            ax, ay = x1 + px, y1 + py
            plate_crop = img[ay:ay + ph, ax:ax + pw]
            if plate_crop.size == 0:
                continue

            # Stage 3: OCR
            ocr = extract_text(plate_crop)

            # Draw plate box
            cv2.rectangle(annotated, (ax, ay), (ax + pw, ay + ph), (0, 0, 255), 2)
            if ocr["plate_text"]:
                cv2.putText(annotated, ocr["plate_text"],
                            (ax, ay - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

            plates_found.append({
                "vehicle_label": v["label"],
                "plate_text": ocr["plate_text"],
                "raw_text": ocr["raw_text"],
                "ocr_confidence": ocr["ocr_confidence"],
                "plate_x": ax, "plate_y": ay,
                "plate_width": pw, "plate_height": ph,
                "plate_crop": _to_base64(plate_crop),
            })

    # Fallback: if no vehicles detected, try whole image
    if not vehicles:
        plate_rects = _find_plate_contours(img)
        for px, py, pw, ph in plate_rects[:3]:
            plate_crop = img[py:py + ph, px:px + pw]
            if plate_crop.size == 0:
                continue
            ocr = extract_text(plate_crop)
            cv2.rectangle(annotated, (px, py), (px + pw, py + ph), (0, 0, 255), 2)
            if ocr["plate_text"]:
                cv2.putText(annotated, ocr["plate_text"],
                            (px, py - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            plates_found.append({
                "vehicle_label": "unknown",
                "plate_text": ocr["plate_text"],
                "raw_text": ocr["raw_text"],
                "ocr_confidence": ocr["ocr_confidence"],
                "plate_x": px, "plate_y": py,
                "plate_width": pw, "plate_height": ph,
                "plate_crop": _to_base64(plate_crop),
            })

    return {
        "vehicle_count": len(vehicles),
        "plate_count": len(plates_found),
        "vehicles": vehicles,
        "plates": plates_found,
        "image_width": w,
        "image_height": h,
        "annotated_image": _to_base64(annotated),
    }
