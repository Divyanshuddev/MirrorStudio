import json
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "frames.json"


class FrameMetadata(BaseModel):
    id: str
    name: str
    category: str
    categoryLabel: str
    assetPath: str
    thumbnailPath: str
    description: str
    accentColor: str
    styleTag: str


class CategoryInfo(BaseModel):
    id: str
    label: str
    count: int


def load_frames_data() -> List[FrameMetadata]:
    if not DATA_PATH.exists():
        return []
    with DATA_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return [FrameMetadata(**item) for item in raw]


router = APIRouter(prefix="/api/frames", tags=["frames"])


@router.get("", response_model=List[FrameMetadata])
def list_frames(
    category: Optional[str] = Query(default=None, description="Filter by category id"),
    q: Optional[str] = Query(default=None, description="Search query by name or description"),
) -> List[FrameMetadata]:
    frames = load_frames_data()
    if category and category != "all":
        frames = [f for f in frames if f.category.lower() == category.lower()]
    if q:
        needle = q.strip().lower()
        frames = [
            f
            for f in frames
            if needle in f.name.lower()
            or needle in f.description.lower()
            or needle in f.categoryLabel.lower()
            or needle in f.styleTag.lower()
        ]
    return frames


@router.get("/categories", response_model=List[CategoryInfo])
def list_categories() -> List[CategoryInfo]:
    frames = load_frames_data()
    counts: dict[str, dict[str, object]] = {}
    for f in frames:
        if f.category not in counts:
            counts[f.category] = {"id": f.category, "label": f.categoryLabel, "count": 0}
        counts[f.category]["count"] = int(counts[f.category]["count"]) + 1
    return [CategoryInfo(**item) for item in counts.values()]


@router.get("/{frame_id}", response_model=FrameMetadata)
def get_frame(frame_id: str) -> FrameMetadata:
    frames = load_frames_data()
    for f in frames:
        if f.id == frame_id:
            return f
    raise HTTPException(status_code=404, detail=f"Frame '{frame_id}' not found")
