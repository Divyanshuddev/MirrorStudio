import localFrames from "@/lib/frames-data.json";
import type { CategoryInfo, FrameMetadata, PhotoAdjustments } from "@/types";

export const ALL_FRAMES: FrameMetadata[] = localFrames as FrameMetadata[];

const DEFAULT_API_URL =
  process.env.NODE_ENV === "production"
    ? "https://mirrorstudio.onrender.com"
    : "http://localhost:8000";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || DEFAULT_API_URL;

const FAVORITES_KEY = "mirror_studio_favorites_v1";
const PREFS_KEY = "mirror_studio_prefs_v1";

export const BASE_CATEGORIES: Array<{ id: FrameMetadata["category"]; label: string }> = [
  { id: "social", label: "Social Media" },
  { id: "classic", label: "Classic Wooden" },
  { id: "luxury", label: "Luxury Gold" },
  { id: "modern", label: "Minimal Modern" },
  { id: "floral", label: "Floral" },
  { id: "vintage", label: "Vintage" },
  { id: "royal", label: "Royal Ornamental" },
  { id: "neon", label: "Neon" },
  { id: "pastel", label: "Cute & Pastel" },
  { id: "festive", label: "Festive" },
  { id: "artistic", label: "Creative Artistic" },
  { id: "anime", label: "Anime" },
  { id: "cartoon", label: "Cartoon" },
  { id: "tvshows", label: "TV Shows" },
  { id: "marvel", label: "Marvel & Hero" },
];

export function buildCategoryList(
  frames: FrameMetadata[],
  favoritesCount: number
): CategoryInfo[] {
  const counts = new Map<string, number>();
  for (const f of frames) {
    counts.set(f.category, (counts.get(f.category) || 0) + 1);
  }
  return [
    { id: "all", label: "All Frames", count: frames.length },
    { id: "favorites", label: "Favorites", count: favoritesCount },
    ...BASE_CATEGORIES.map((c) => ({
      id: c.id,
      label: c.label,
      count: counts.get(c.id) || 0,
    })),
  ];
}

export async function fetchFramesFromApi(): Promise<{
  frames: FrameMetadata[];
  backendOnline: boolean;
}> {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 5000);
    const res = await fetch(`${API_BASE_URL}/api/frames`, {
      signal: controller.signal,
      cache: "no-store",
    });
    clearTimeout(timer);
    if (!res.ok) {
      return { frames: ALL_FRAMES, backendOnline: false };
    }
    const data = (await res.json()) as FrameMetadata[];
    if (Array.isArray(data) && data.length > 0) {
      return { frames: data, backendOnline: true };
    }
    return { frames: ALL_FRAMES, backendOnline: false };
  } catch {
    return { frames: ALL_FRAMES, backendOnline: false };
  }
}

export async function processImageViaBackend(
  rawDataUrl: string,
  frameId: string,
  adjustments: PhotoAdjustments,
  outputFormat: "png" | "jpeg"
): Promise<Blob> {
  const rawResponse = await fetch(rawDataUrl);
  const imageBlob = await rawResponse.blob();

  const form = new FormData();
  form.append("image", imageBlob, "capture.png");
  form.append("frame_id", frameId);
  form.append("brightness", adjustments.brightness.toFixed(2));
  form.append("contrast", adjustments.contrast.toFixed(2));
  form.append("zoom", adjustments.zoom.toFixed(2));
  form.append("mirror", String(adjustments.mirror));
  form.append("output_format", outputFormat);

  const res = await fetch(`${API_BASE_URL}/api/process-image`, {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`Backend processing failed (${res.status}): ${detail}`);
  }
  return await res.blob();
}

export function loadFavoriteIds(): string[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(FAVORITES_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((x) => typeof x === "string") : [];
  } catch {
    return [];
  }
}

export function saveFavoriteIds(ids: string[]): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(FAVORITES_KEY, JSON.stringify(ids));
  } catch {
    // Ignore storage quota errors
  }
}

export interface StudioPreferences {
  countdownSeconds: 0 | 3 | 5;
  lastFrameId: string;
}

export function loadStudioPreferences(): StudioPreferences {
  const defaults: StudioPreferences = {
    countdownSeconds: 3,
    lastFrameId: "social-01",
  };
  if (typeof window === "undefined") return defaults;
  try {
    const raw = window.localStorage.getItem(PREFS_KEY);
    if (!raw) return defaults;
    const parsed = JSON.parse(raw) as Partial<StudioPreferences>;
    return {
      countdownSeconds:
        parsed.countdownSeconds === 0 ||
        parsed.countdownSeconds === 3 ||
        parsed.countdownSeconds === 5
          ? parsed.countdownSeconds
          : 3,
      lastFrameId:
        typeof parsed.lastFrameId === "string" ? parsed.lastFrameId : defaults.lastFrameId,
    };
  } catch {
    return defaults;
  }
}

export function saveStudioPreferences(prefs: StudioPreferences): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
  } catch {
    // Ignore storage quota errors
  }
}
