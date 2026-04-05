# AWS Deployment Guide — Project CV-08 License Plate Recognition

---

## AWS Services for License Plate Recognition

### 1. Ready-to-Use AI (No Model Needed)

| Service                    | What it does                                                                 | When to use                                        |
|----------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Amazon Rekognition**     | Detect vehicles and text in images — returns bounding boxes + text          | Replace your YOLOv8 + Tesseract pipeline           |
| **Amazon Textract**        | Extract text from cropped plate regions with high accuracy                   | Replace your Tesseract OCR stage                   |
| **Amazon Bedrock**         | Claude Vision for plate text extraction and vehicle analysis via prompt      | When you need flexible plate reading               |

> **Amazon Rekognition + Amazon Textract** replace your 3-stage YOLOv8 + OpenCV + Tesseract pipeline. Rekognition detects vehicles, Textract reads the plate text.

### 2. Host Your Own Model (Keep Current Stack)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **AWS App Runner**         | Run backend container — simplest, no VPC or cluster needed          | Quickest path to production                           |
| **Amazon ECS Fargate**     | Run backend + cv-service containers in a private VPC                | Best match for your current microservice architecture |
| **Amazon ECR**             | Store your Docker images                                            | Used with App Runner, ECS, or EKS                     |

### 3. Supporting Services

| Service                  | Purpose                                                                   |
|--------------------------|---------------------------------------------------------------------------|
| **Amazon S3**            | Store uploaded vehicle images and plate recognition results               |
| **Amazon DynamoDB**      | Store plate recognition logs and vehicle records                          |
| **AWS Secrets Manager**  | Store API keys and connection strings instead of .env files               |
| **Amazon CloudWatch**    | Track recognition latency, plate counts, request volume                   |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  S3 + CloudFront — React Frontend                           │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  AWS App Runner / ECS Fargate — Backend (FastAPI :8000)     │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ ECS Fargate       │    │ Amazon Rekognition + Textract      │
│ CV Service :8001  │    │ Vehicle detection + plate OCR      │
│ YOLOv8+OpenCV     │    │ No Tesseract install needed        │
│ +Tesseract        │    │                                    │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
aws configure
AWS_REGION=eu-west-2
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
```

---

## Step 1 — Create ECR and Push Images

```bash
aws ecr create-repository --repository-name lpr/cv-service --region $AWS_REGION
aws ecr create-repository --repository-name lpr/backend --region $AWS_REGION
ECR=$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR
docker build -f docker/Dockerfile.cv-service -t $ECR/lpr/cv-service:latest ./cv-service
docker push $ECR/lpr/cv-service:latest
docker build -f docker/Dockerfile.backend -t $ECR/lpr/backend:latest ./backend
docker push $ECR/lpr/backend:latest
```

---

## Step 2 — Deploy with App Runner

```bash
aws apprunner create-service \
  --service-name lpr-backend \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "'$ECR'/lpr/backend:latest",
      "ImageRepositoryType": "ECR",
      "ImageConfiguration": {
        "Port": "8000",
        "RuntimeEnvironmentVariables": {
          "CV_SERVICE_URL": "http://cv-service:8001"
        }
      }
    }
  }' \
  --instance-configuration '{"Cpu": "1 vCPU", "Memory": "2 GB"}' \
  --region $AWS_REGION
```

---

## Option B — Use Amazon Rekognition + Textract

```python
import boto3

rekognition = boto3.client("rekognition", region_name="eu-west-2")
textract = boto3.client("textract", region_name="eu-west-2")

def recognize_plate(image_bytes: bytes) -> dict:
    # Stage 1: Detect vehicles
    labels_response = rekognition.detect_labels(
        Image={"Bytes": image_bytes}, MaxLabels=20, MinConfidence=60
    )
    vehicles = [l for l in labels_response["Labels"] if l["Name"] in ["Car", "Truck", "Bus", "Motorcycle"]]
    # Stage 2: Extract text (plate)
    text_response = textract.detect_document_text(Document={"Bytes": image_bytes})
    lines = [b["Text"] for b in text_response["Blocks"] if b["BlockType"] == "LINE"]
    # Filter plate-like text (uppercase alphanumeric, 5-8 chars)
    plates = [t for t in lines if len(t) >= 5 and t.replace(" ", "").isalnum() and t == t.upper()]
    return {
        "vehicles": [{"type": v["Name"], "confidence": round(v["Confidence"], 2)} for v in vehicles],
        "plates": plates,
        "plate_text": plates[0] if plates else "Not detected"
    }
```

---

## Estimated Monthly Cost

| Service                    | Tier              | Est. Cost          |
|----------------------------|-------------------|--------------------|
| App Runner (backend)       | 1 vCPU / 2 GB     | ~$20–25/month      |
| App Runner (cv-service)    | 1 vCPU / 2 GB     | ~$20–25/month      |
| ECR + S3 + CloudFront      | Standard          | ~$3–7/month        |
| Amazon Rekognition         | 1M images free    | $0 (free tier)     |
| Amazon Textract            | Pay per page      | ~$1.50/1000 pages  |
| **Total (Option A)**       |                   | **~$43–57/month**  |
| **Total (Option B)**       |                   | **~$23–32/month**  |

For exact estimates → https://calculator.aws

---

## Teardown

```bash
aws ecr delete-repository --repository-name lpr/backend --force
aws ecr delete-repository --repository-name lpr/cv-service --force
```
