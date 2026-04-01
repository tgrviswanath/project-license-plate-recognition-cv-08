from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    SERVICE_NAME: str = "License Plate Recognition CV Service"
    SERVICE_VERSION: str = "1.0.0"
    SERVICE_PORT: int = 8001
    YOLO_MODEL: str = "yolov8n.pt"          # used for vehicle detection
    VEHICLE_CONF: float = 0.4               # vehicle detection confidence
    PLATE_CONF: float = 0.3                 # plate region confidence
    TESSERACT_CMD: str = ""                 # leave empty for system default
    MAX_IMAGE_SIZE: int = 1280

    class Config:
        env_file = ".env"


settings = Settings()
