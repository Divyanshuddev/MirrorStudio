import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.frames import load_frames_data, router as frames_router
from routes.image_processing import router as image_router

app = FastAPI(
    title="Mirror Studio API",
    description="Frame metadata and optional privacy-first in-memory image composition API for Virtual Mirror Studio.",
    version="1.0.0",
)

raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,https://mirror-studio-ruddy.vercel.app",
)
allowed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
origin_regex = os.getenv("CORS_ORIGIN_REGEX", r"https://.*\.vercel\.app")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=origin_regex or None,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, object]:
    frames = load_frames_data()
    return {
        "status": "ok",
        "service": "mirror-studio-backend",
        "frameCount": len(frames),
        "storage": "none (zero photo persistence)",
    }


app.include_router(frames_router)
app.include_router(image_router)
