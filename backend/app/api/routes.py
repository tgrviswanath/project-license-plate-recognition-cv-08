from fastapi import APIRouter, HTTPException, UploadFile, File
from app.core.service import recognize_plate
import httpx

router = APIRouter(prefix="/api/v1", tags=["lpr"])


def _handle(e: Exception):
    if isinstance(e, httpx.ConnectError):
        raise HTTPException(status_code=503, detail="CV service unavailable")
    if isinstance(e, httpx.HTTPStatusError):
        raise HTTPException(status_code=e.response.status_code, detail=e.response.text)
    raise HTTPException(status_code=500, detail=str(e))


@router.post("/recognize")
async def recognize(file: UploadFile = File(...)):
    try:
        content = await file.read()
        return await recognize_plate(file.filename, content, file.content_type or "image/jpeg")
    except Exception as e:
        _handle(e)
