import io
import os
import urllib.request
from pathlib import Path
from typing import Literal

import resvg_py
from PIL import Image, ImageEnhance, ImageOps

from routes.frames import load_frames_data

DEFAULT_PUBLIC_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "public"
PUBLIC_DIR = Path(os.getenv("FRAMES_PUBLIC_DIR", str(DEFAULT_PUBLIC_DIR))).resolve()
FRONTEND_PUBLIC_URL = os.getenv(
    "FRONTEND_PUBLIC_URL",
    "https://mirror-studio-ruddy.vercel.app",
).rstrip("/")


def _cover_crop(image: Image.Image, target_width: int, target_height: int) -> Image.Image:
    """Resize and center-crop an image to fill target dimensions while preserving aspect ratio."""
    src_w, src_h = image.size
    target_ratio = target_width / target_height
    src_ratio = src_w / src_h

    if src_ratio > target_ratio:
        new_w = int(round(src_h * target_ratio))
        left = (src_w - new_w) // 2
        cropped = image.crop((left, 0, left + new_w, src_h))
    else:
        new_h = int(round(src_w / target_ratio))
        top = (src_h - new_h) // 2
        cropped = image.crop((0, top, src_w, top + new_h))

    return cropped.resize((target_width, target_height), Image.Resampling.LANCZOS)


def _apply_zoom(image: Image.Image, zoom: float) -> Image.Image:
    """Apply centered zoom >= 1.0 (or slight zoom-out padding if < 1.0) maintaining canvas dimensions."""
    w, h = image.size
    if abs(zoom - 1.0) < 0.005:
        return image

    if zoom > 1.0:
        crop_w = max(1, int(round(w / zoom)))
        crop_h = max(1, int(round(h / zoom)))
        left = (w - crop_w) // 2
        top = (h - crop_h) // 2
        cropped = image.crop((left, top, left + crop_w, top + crop_h))
        return cropped.resize((w, h), Image.Resampling.LANCZOS)

    # Zoom out (< 1.0): shrink and center on warm neutral backdrop
    scaled_w = max(1, int(round(w * zoom)))
    scaled_h = max(1, int(round(h * zoom)))
    resized = image.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (w, h), (36, 36, 36, 255))
    canvas.paste(resized, ((w - scaled_w) // 2, (h - scaled_h) // 2))
    return canvas


def _load_frame_bytes(frame_id: str) -> tuple[bytes, str]:
    frames = load_frames_data()
    frame = next((f for f in frames if f.id == frame_id), None)
    if frame is None:
        raise ValueError(f"Unknown frame_id: {frame_id}")

    relative_asset = frame.assetPath.lstrip("/")
    candidate = (PUBLIC_DIR / relative_asset).resolve()
    if str(candidate).startswith(str(PUBLIC_DIR)) and candidate.exists():
        return candidate.read_bytes(), candidate.suffix.lower()

    if FRONTEND_PUBLIC_URL:
        remote_url = f"{FRONTEND_PUBLIC_URL}/{relative_asset}"
        with urllib.request.urlopen(remote_url, timeout=10) as resp:
            return resp.read(), Path(relative_asset).suffix.lower()

    raise FileNotFoundError(f"Frame asset missing on disk: {relative_asset}")


def _render_svg_to_rgba(svg_bytes: bytes, target_width: int, target_height: int) -> Image.Image:
    """Render SVG bytes to an RGBA Pillow Image without requiring system libcairo."""
    try:
        png_bytes = resvg_py.svg_to_bytes(
            svg_string=svg_bytes.decode("utf-8"),
            width=target_width,
            height=target_height,
        )
    except Exception:
        # Optional fallback to cairosvg when available
        import cairosvg

        png_bytes = cairosvg.svg2png(
            bytestring=svg_bytes,
            output_width=target_width,
            output_height=target_height,
        )

    with Image.open(io.BytesIO(png_bytes)) as overlay_raw:
        return overlay_raw.convert("RGBA")


def composite_photo_with_frame(
    image_bytes: bytes,
    frame_id: str,
    brightness: float = 1.0,
    contrast: float = 1.0,
    zoom: float = 1.0,
    mirror: bool = False,
    output_format: Literal["png", "jpeg"] = "png",
    target_width: int = 1200,
    target_height: int = 900,
) -> tuple[bytes, str]:
    """Composite an uploaded photo with a decorative SVG/PNG frame strictly in memory."""
    frame_bytes, ext = _load_frame_bytes(frame_id)

    with Image.open(io.BytesIO(image_bytes)) as raw_img:
        photo = ImageOps.exif_transpose(raw_img).convert("RGBA")

    if mirror:
        photo = ImageOps.mirror(photo)

    photo = _cover_crop(photo, target_width, target_height)
    photo = _apply_zoom(photo, max(0.7, min(2.2, zoom)))

    if abs(brightness - 1.0) > 0.005:
        photo = ImageEnhance.Brightness(photo).enhance(max(0.3, min(2.0, brightness)))
    if abs(contrast - 1.0) > 0.005:
        photo = ImageEnhance.Contrast(photo).enhance(max(0.3, min(2.0, contrast)))

    if ext == ".svg":
        overlay = _render_svg_to_rgba(frame_bytes, target_width, target_height)
    else:
        with Image.open(io.BytesIO(frame_bytes)) as overlay_raw:
            overlay = overlay_raw.convert("RGBA").resize(
                (target_width, target_height), Image.Resampling.LANCZOS
            )

    composited = Image.alpha_composite(photo, overlay)

    out_buf = io.BytesIO()
    if output_format == "jpeg":
        composited.convert("RGB").save(out_buf, format="JPEG", quality=94, optimize=True)
        media_type = "image/jpeg"
    else:
        composited.save(out_buf, format="PNG", optimize=True)
        media_type = "image/png"

    return out_buf.getvalue(), media_type
