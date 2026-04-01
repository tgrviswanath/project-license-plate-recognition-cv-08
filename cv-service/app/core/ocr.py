"""
License plate OCR pipeline.
Steps:
  1. Crop plate region from image
  2. Upscale for better OCR accuracy
  3. Grayscale → denoise → threshold
  4. Tesseract with plate-optimized config
  5. Post-process: remove non-alphanumeric chars
"""
import cv2
import numpy as np
import pytesseract
import re
from app.core.config import settings

if settings.TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD

# Tesseract config optimized for license plates
TESS_CONFIG = "--oem 3 --psm 8 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def _preprocess_plate(crop: np.ndarray) -> np.ndarray:
    # Upscale 3x for better OCR
    h, w = crop.shape[:2]
    crop = cv2.resize(crop, (w * 3, h * 3), interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return thresh


def extract_text(plate_crop: np.ndarray) -> dict:
    processed = _preprocess_plate(plate_crop)
    raw_text = pytesseract.image_to_string(processed, config=TESS_CONFIG).strip()
    # Clean: keep only alphanumeric
    cleaned = re.sub(r"[^A-Z0-9]", "", raw_text.upper())
    confidence = 0
    try:
        data = pytesseract.image_to_data(processed, config=TESS_CONFIG,
                                          output_type=pytesseract.Output.DICT)
        confs = [int(c) for c in data["conf"] if str(c).lstrip("-").isdigit() and int(c) > 0]
        confidence = int(sum(confs) / len(confs)) if confs else 0
    except Exception:
        pass
    return {"raw_text": raw_text, "plate_text": cleaned, "ocr_confidence": confidence}
