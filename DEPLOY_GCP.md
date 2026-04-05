# GCP Deployment Guide — Project CV-08 License Plate Recognition

---

## GCP Services for License Plate Recognition

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Cloud Vision API**                 | Detect vehicles and read text from images including license plates           | Replace your YOLOv8 + Tesseract pipeline           |
| **Cloud Document AI**                | Extract text from cropped plate regions with high accuracy                   | Replace your Tesseract OCR stage                   |
| **Vertex AI Gemini Vision**          | Gemini Pro Vision for plate text extraction and vehicle analysis via prompt  | When you need flexible plate reading               |

> **Cloud Vision API + Cloud Document AI** replace your 3-stage YOLOv8 + OpenCV + Tesseract pipeline. Vision detects vehicles and text, Document AI reads the plate text accurately.

### 2. Host Your Own Model (Keep Current Stack)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Cloud Run**              | Run backend + cv-service containers — serverless, scales to zero    | Best match for your current microservice architecture |
| **Artifact Registry**      | Store your Docker images                                            | Used with Cloud Run or GKE                            |

### 3. Supporting Services

| Service                        | Purpose                                                                   |
|--------------------------------|---------------------------------------------------------------------------|
| **Cloud Storage**              | Store uploaded vehicle images and plate recognition results               |
| **Firestore**                  | Store plate recognition logs and vehicle records                          |
| **Secret Manager**             | Store API keys and connection strings instead of .env files               |
| **Cloud Monitoring + Logging** | Track recognition latency, plate counts, request volume                   |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Firebase Hosting — React Frontend                          │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Cloud Run — Backend (FastAPI :8000)                        │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal HTTPS
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Cloud Run         │    │ Cloud Vision API + Document AI     │
│ CV Service :8001  │    │ Vehicle detection + plate OCR      │
│ YOLOv8+OpenCV     │    │ No Tesseract install needed        │
│ +Tesseract        │    │                                    │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
gcloud auth login
gcloud projects create lpr-cv-project --name="License Plate Recognition"
gcloud config set project lpr-cv-project
gcloud services enable run.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com vision.googleapis.com \
  documentai.googleapis.com firestore.googleapis.com \
  storage.googleapis.com cloudbuild.googleapis.com
```

---

## Step 1 — Create Artifact Registry and Push Images

```bash
GCP_REGION=europe-west2
gcloud artifacts repositories create lpr-repo \
  --repository-format=docker --location=$GCP_REGION
gcloud auth configure-docker $GCP_REGION-docker.pkg.dev
AR=$GCP_REGION-docker.pkg.dev/lpr-cv-project/lpr-repo
docker build -f docker/Dockerfile.cv-service -t $AR/cv-service:latest ./cv-service
docker push $AR/cv-service:latest
docker build -f docker/Dockerfile.backend -t $AR/backend:latest ./backend
docker push $AR/backend:latest
```

---

## Step 2 — Deploy to Cloud Run

```bash
gcloud run deploy cv-service \
  --image $AR/cv-service:latest --region $GCP_REGION \
  --port 8001 --no-allow-unauthenticated \
  --min-instances 1 --max-instances 3 --memory 2Gi --cpu 1

CV_URL=$(gcloud run services describe cv-service --region $GCP_REGION --format "value(status.url)")

gcloud run deploy backend \
  --image $AR/backend:latest --region $GCP_REGION \
  --port 8000 --allow-unauthenticated \
  --min-instances 1 --max-instances 5 --memory 1Gi --cpu 1 \
  --set-env-vars CV_SERVICE_URL=$CV_URL
```

---

## Option B — Use Cloud Vision API + Document AI

```python
from google.cloud import vision, documentai_v1 as documentai

vision_client = vision.ImageAnnotatorClient()
doc_client = documentai.DocumentProcessorServiceClient()

def recognize_plate(image_bytes: bytes) -> dict:
    # Stage 1: Detect vehicles and text
    image = vision.Image(content=image_bytes)
    obj_response = vision_client.object_localization(image=image)
    vehicles = [o for o in obj_response.localized_object_annotations
                if o.name.lower() in ["car", "truck", "bus", "vehicle"]]
    # Stage 2: Extract text
    text_response = vision_client.text_detection(image=image)
    texts = [t.description for t in text_response.text_annotations[1:]]
    plates = [t for t in texts if len(t) >= 5 and t.replace(" ", "").isalnum() and t == t.upper()]
    return {
        "vehicles": [{"type": v.name, "confidence": round(v.score * 100, 2)} for v in vehicles],
        "plates": plates,
        "plate_text": plates[0] if plates else "Not detected"
    }
```

---

## Estimated Monthly Cost

| Service                    | Tier                  | Est. Cost          |
|----------------------------|-----------------------|--------------------|
| Cloud Run (backend)        | 1 vCPU / 1 GB         | ~$10–15/month      |
| Cloud Run (cv-service)     | 1 vCPU / 2 GB         | ~$12–18/month      |
| Artifact Registry          | Storage               | ~$1–2/month        |
| Firebase Hosting           | Free tier             | $0                 |
| Cloud Vision API           | 1k units free/month   | $0 (free tier)     |
| Cloud Document AI          | Pay per page          | ~$1.50/1000 pages  |
| **Total (Option A)**       |                       | **~$23–35/month**  |
| **Total (Option B)**       |                       | **~$13–20/month**  |

For exact estimates → https://cloud.google.com/products/calculator

---

## Teardown

```bash
gcloud run services delete backend --region $GCP_REGION --quiet
gcloud run services delete cv-service --region $GCP_REGION --quiet
gcloud artifacts repositories delete lpr-repo --location=$GCP_REGION --quiet
gcloud projects delete lpr-cv-project
```
