from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from services.image_service import composite_photo_with_frame

router = APIRouter(prefix="/api", tags=["image-processing"])


@router.post("/process-image")
async def process_image(
    image: UploadFile = File(..., description="Captured photograph file"),
    frame_id: str = Form(..., description="Selected frame ID"),
    brightness: float = Form(1.0),
    contrast: float = Form(1.0),
    zoom: float = Form(1.0),
    mirror: bool = Form(False),
    output_format: Literal["png", "jpeg"] = Form("png"),
) -> Response:
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    raw_bytes = await image.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty")

    try:
        processed_bytes, media_type = composite_photo_with_frame(
            image_bytes=raw_bytes,
            frame_id=frame_id,
            brightness=brightness,
            contrast=contrast,
            zoom=zoom,
            mirror=mirror,
            output_format=output_format,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Image processing failed: {exc}") from exc

    ext = "jpg" if output_format == "jpeg" else "png"
    return Response(
        content=processed_bytes,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="mirror-studio-{frame_id}.{ext}"',
            "Cache-Control": "no-store",
        },
    )
