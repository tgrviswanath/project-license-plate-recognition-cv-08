# Azure Deployment Guide — Project CV-08 License Plate Recognition

---

## Azure Services for License Plate Recognition

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Azure AI Vision**                  | Detect vehicles and read text from images including license plates           | Replace your YOLOv8 + Tesseract pipeline           |
| **Azure AI Document Intelligence**   | Extract text from cropped plate regions with high accuracy                   | Replace your Tesseract OCR stage                   |
| **Azure OpenAI Vision**              | GPT-4V for plate text extraction and vehicle analysis via prompt             | When you need flexible plate reading               |

> **Azure AI Vision + Azure AI Document Intelligence** replace your 3-stage YOLOv8 + OpenCV + Tesseract pipeline. Vision detects vehicles, Document Intelligence reads the plate text.

### 2. Host Your Own Model (Keep Current Stack)

| Service                        | What it does                                                        | When to use                                           |
|--------------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Azure Container Apps**       | Run your 3 Docker containers (frontend, backend, cv-service)        | Best match for your current microservice architecture |
| **Azure Container Registry**   | Store your Docker images                                            | Used with Container Apps or AKS                       |

### 3. Supporting Services

| Service                       | Purpose                                                                  |
|-------------------------------|--------------------------------------------------------------------------|
| **Azure Blob Storage**        | Store uploaded vehicle images and plate recognition results              |
| **Azure Cosmos DB**           | Store plate recognition logs and vehicle records                         |
| **Azure Key Vault**           | Store API keys and connection strings instead of .env files              |
| **Azure Monitor + App Insights** | Track recognition latency, plate counts, request volume              |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Azure Static Web Apps — React Frontend                     │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Azure Container Apps — Backend (FastAPI :8000)             │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Container Apps    │    │ Azure AI Vision + Doc Intelligence │
│ CV Service :8001  │    │ Vehicle detection + plate OCR      │
│ YOLOv8+OpenCV     │    │ No Tesseract install needed        │
│ +Tesseract        │    │                                    │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
az login
az group create --name rg-lpr --location uksouth
az extension add --name containerapp --upgrade
```

---

## Step 1 — Create Container Registry and Push Images

```bash
az acr create --resource-group rg-lpr --name lpracr --sku Basic --admin-enabled true
az acr login --name lpracr
ACR=lpracr.azurecr.io
docker build -f docker/Dockerfile.cv-service -t $ACR/cv-service:latest ./cv-service
docker push $ACR/cv-service:latest
docker build -f docker/Dockerfile.backend -t $ACR/backend:latest ./backend
docker push $ACR/backend:latest
```

---

## Step 2 — Deploy Container Apps

```bash
az containerapp env create --name lpr-env --resource-group rg-lpr --location uksouth

az containerapp create \
  --name cv-service --resource-group rg-lpr \
  --environment lpr-env --image $ACR/cv-service:latest \
  --registry-server $ACR --target-port 8001 --ingress internal \
  --min-replicas 1 --max-replicas 3 --cpu 1 --memory 2.0Gi

az containerapp create \
  --name backend --resource-group rg-lpr \
  --environment lpr-env --image $ACR/backend:latest \
  --registry-server $ACR --target-port 8000 --ingress external \
  --min-replicas 1 --max-replicas 5 --cpu 0.5 --memory 1.0Gi \
  --env-vars CV_SERVICE_URL=http://cv-service:8001
```

---

## Option B — Use Azure AI Vision + Document Intelligence

```python
from azure.ai.vision.imageanalysis import ImageAnalysisClient
from azure.ai.vision.imageanalysis.models import VisualFeatures
from azure.ai.formrecognizer import DocumentAnalysisClient
from azure.core.credentials import AzureKeyCredential

vision_client = ImageAnalysisClient(
    endpoint=os.getenv("AZURE_VISION_ENDPOINT"),
    credential=AzureKeyCredential(os.getenv("AZURE_VISION_KEY"))
)
doc_client = DocumentAnalysisClient(
    endpoint=os.getenv("AZURE_DOC_INTELLIGENCE_ENDPOINT"),
    credential=AzureKeyCredential(os.getenv("AZURE_DOC_INTELLIGENCE_KEY"))
)

def recognize_plate(image_bytes: bytes) -> dict:
    # Detect vehicles
    result = vision_client.analyze(image_data=image_bytes, visual_features=[VisualFeatures.OBJECTS])
    vehicles = [obj for obj in (result.objects.list if result.objects else [])
                if any(t.name.lower() in ["car", "truck", "bus"] for t in obj.tags)]
    # Extract text
    poller = doc_client.begin_analyze_document("prebuilt-read", image_bytes)
    text_result = poller.result()
    lines = [line.content for page in text_result.pages for line in page.lines]
    plates = [t for t in lines if len(t) >= 5 and t.replace(" ", "").isalnum() and t == t.upper()]
    return {
        "vehicles": [{"type": v.tags[0].name if v.tags else "vehicle"} for v in vehicles],
        "plates": plates,
        "plate_text": plates[0] if plates else "Not detected"
    }
```

---

## Estimated Monthly Cost

| Service                  | Tier      | Est. Cost         |
|--------------------------|-----------|-------------------|
| Container Apps (backend) | 0.5 vCPU  | ~$10–15/month     |
| Container Apps (cv-svc)  | 1 vCPU    | ~$15–20/month     |
| Container Registry       | Basic     | ~$5/month         |
| Static Web Apps          | Free      | $0                |
| Azure AI Vision          | F0 free   | $0 (5k calls)     |
| Doc Intelligence         | S0 tier   | Pay per page      |
| **Total (Option A)**     |           | **~$30–40/month** |
| **Total (Option B)**     |           | **~$15–25/month** |

For exact estimates → https://calculator.azure.com

---

## Teardown

```bash
az group delete --name rg-lpr --yes --no-wait
```
