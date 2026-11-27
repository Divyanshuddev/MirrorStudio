import type { PhotoAdjustments } from "@/types";

export const EXPORT_WIDTH = 1600;
export const EXPORT_HEIGHT = 1200;

export const DEFAULT_ADJUSTMENTS: PhotoAdjustments = {
  brightness: 1,
  contrast: 1,
  zoom: 1,
  mirror: false,
};

const imageCache = new Map<string, HTMLImageElement>();

export function loadImageCached(src: string): Promise<HTMLImageElement> {
  const existing = imageCache.get(src);
  if (existing && existing.complete && existing.naturalWidth > 0) {
    return Promise.resolve(existing);
  }
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => {
      imageCache.set(src, img);
      resolve(img);
    };
    img.onerror = () => reject(new Error(`Failed to load asset: ${src}`));
    img.src = src;
  });
}

/**
 * Capture the current live video frame into a clean 4:3 raw snapshot
 * in natural (un-mirrored) camera orientation so text & portraits remain consistent.
 */
export function captureRawVideoSnapshot(video: HTMLVideoElement): string {
  const srcW = video.videoWidth || 1280;
  const srcH = video.videoHeight || 960;

  const canvas = document.createElement("canvas");
  canvas.width = EXPORT_WIDTH;
  canvas.height = EXPORT_HEIGHT;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas 2D context unavailable");

  // Object-cover crop to 4:3 matching the live mirror viewport
  const targetRatio = EXPORT_WIDTH / EXPORT_HEIGHT;
  const srcRatio = srcW / srcH;

  let sx = 0;
  let sy = 0;
  let sw = srcW;
  let sh = srcH;

  if (srcRatio > targetRatio) {
    sw = srcH * targetRatio;
    sx = (srcW - sw) / 2;
  } else {
    sh = srcW / targetRatio;
    sy = (srcH - sh) / 2;
  }

  ctx.drawImage(video, sx, sy, sw, sh, 0, 0, EXPORT_WIDTH, EXPORT_HEIGHT);
  return canvas.toDataURL("image/png");
}

/**
 * Composite a raw captured photograph with photo adjustments and the selected SVG mirror frame.
 * Adjustments (brightness, contrast, zoom, mirror) affect only the photograph layer, keeping the frame sharp.
 */
export async function composeFramedPhoto(
  rawDataUrl: string,
  frameAssetPath: string,
  adjustments: PhotoAdjustments,
  width = EXPORT_WIDTH,
  height = EXPORT_HEIGHT
): Promise<string> {
  const [photoImg, frameImg] = await Promise.all([
    loadImageCached(rawDataUrl),
    loadImageCached(frameAssetPath),
  ]);

  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas 2D context unavailable");

  // Warm charcoal backdrop if user zooms out below 1.0x
  ctx.fillStyle = "#242424";
  ctx.fillRect(0, 0, width, height);

  ctx.save();
  ctx.filter = `brightness(${Math.round(adjustments.brightness * 100)}%) contrast(${Math.round(
    adjustments.contrast * 100
  )}%)`;

  ctx.translate(width / 2, height / 2);
  if (adjustments.mirror) {
    ctx.scale(-1, 1);
  }
  const zoom = Math.max(0.85, Math.min(2.0, adjustments.zoom));
  ctx.scale(zoom, zoom);

  // Draw cover-fitted photograph centered at origin
  const srcRatio = photoImg.naturalWidth / photoImg.naturalHeight;
  const dstRatio = width / height;
  let drawW = width;
  let drawH = height;
  if (srcRatio > dstRatio) {
    drawW = height * srcRatio;
  } else {
    drawH = width / srcRatio;
  }
  ctx.drawImage(photoImg, -drawW / 2, -drawH / 2, drawW, drawH);
  ctx.restore();

  // Reset filter before layering the decorative mirror frame
  ctx.filter = "none";
  ctx.drawImage(frameImg, 0, 0, width, height);

  return canvas.toDataURL("image/png");
}

export async function exportFramedBlob(
  rawDataUrl: string,
  frameAssetPath: string,
  adjustments: PhotoAdjustments,
  format: "png" | "jpeg"
): Promise<Blob> {
  const [photoImg, frameImg] = await Promise.all([
    loadImageCached(rawDataUrl),
    loadImageCached(frameAssetPath),
  ]);

  const canvas = document.createElement("canvas");
  canvas.width = EXPORT_WIDTH;
  canvas.height = EXPORT_HEIGHT;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas 2D context unavailable");

  ctx.fillStyle = "#242424";
  ctx.fillRect(0, 0, EXPORT_WIDTH, EXPORT_HEIGHT);

  ctx.save();
  ctx.filter = `brightness(${Math.round(adjustments.brightness * 100)}%) contrast(${Math.round(
    adjustments.contrast * 100
  )}%)`;
  ctx.translate(EXPORT_WIDTH / 2, EXPORT_HEIGHT / 2);
  if (adjustments.mirror) {
    ctx.scale(-1, 1);
  }
  const zoom = Math.max(0.85, Math.min(2.0, adjustments.zoom));
  ctx.scale(zoom, zoom);
  ctx.drawImage(photoImg, -EXPORT_WIDTH / 2, -EXPORT_HEIGHT / 2, EXPORT_WIDTH, EXPORT_HEIGHT);
  ctx.restore();

  ctx.filter = "none";
  ctx.drawImage(frameImg, 0, 0, EXPORT_WIDTH, EXPORT_HEIGHT);

  const mime = format === "jpeg" ? "image/jpeg" : "image/png";
  const quality = format === "jpeg" ? 0.94 : undefined;

  return await new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (blob) resolve(blob);
        else reject(new Error("Failed to export canvas blob"));
      },
      mime,
      quality
    );
  });
}

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}
