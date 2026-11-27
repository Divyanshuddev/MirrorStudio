export type FrameCategoryId =
  | "all"
  | "favorites"
  | "social"
  | "classic"
  | "luxury"
  | "modern"
  | "floral"
  | "vintage"
  | "royal"
  | "neon"
  | "pastel"
  | "festive"
  | "artistic"
  | "anime"
  | "cartoon"
  | "tvshows"
  | "marvel";

export interface FrameMetadata {
  id: string;
  name: string;
  category: Exclude<FrameCategoryId, "all" | "favorites">;
  categoryLabel: string;
  assetPath: string;
  thumbnailPath: string;
  description: string;
  accentColor: string;
  styleTag: string;
}

export interface CategoryInfo {
  id: FrameCategoryId;
  label: string;
  count: number;
}

export interface PhotoAdjustments {
  brightness: number; // 0.5 to 1.5 (1 = normal)
  contrast: number; // 0.5 to 1.5 (1 = normal)
  zoom: number; // 0.85 to 2.0 (1 = normal)
  mirror: boolean; // false = natural photo orientation
}

export interface CapturedPhoto {
  id: string;
  rawDataUrl: string;
  compositeDataUrl: string;
  frameId: string;
  frameName: string;
  adjustments: PhotoAdjustments;
  capturedAt: string;
}

export type CameraStatus =
  | "idle"
  | "requesting"
  | "active"
  | "denied"
  | "not-found"
  | "error";

export interface CameraDeviceInfo {
  deviceId: string;
  label: string;
}
