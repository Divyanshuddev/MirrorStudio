"use client";

import React from "react";
import {
  Contrast,
  Download,
  FlipHorizontal2,
  RotateCcw,
  Server,
  Sun,
  ZoomIn,
  RefreshCw,
} from "lucide-react";
import type { PhotoAdjustments } from "@/types";

interface PhotoEditorProps {
  adjustments: PhotoAdjustments;
  isExporting: boolean;
  backendOnline: boolean;
  onChange: (next: PhotoAdjustments) => void;
  onReset: () => void;
  onRetake: () => void;
  onDownloadLocal: (format: "png" | "jpeg") => void;
  onDownloadViaBackend: (format: "png" | "jpeg") => void;
}

export function PhotoEditor({
  adjustments,
  isExporting,
  backendOnline,
  onChange,
  onReset,
  onRetake,
  onDownloadLocal,
  onDownloadViaBackend,
}: PhotoEditorProps) {
  return (
    <div className="flex flex-col gap-4 rounded-xl border-2 border-[#111312] bg-[#F4F7F5] p-4 shadow-[3px_3px_0px_#111312] sm:p-5">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-display text-base font-extrabold text-[#111312] uppercase">
            Photo Adjustments
          </h3>
          <p className="text-xs text-[#4B554F]">
            Applied live and baked into your PNG/JPEG export
          </p>
        </div>
        <button
          type="button"
          onClick={onReset}
          className="inline-flex items-center gap-1.5 rounded-full border-2 border-[#111312] bg-[#E8ECE9] px-3 py-1 text-xs font-bold text-[#111312] transition-colors hover:bg-[#D7DDD9]"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Reset
        </button>
      </div>

      {/* Sliders */}
      <div className="space-y-3.5">
        <label className="block">
          <div className="mb-1.5 flex items-center justify-between text-xs font-bold text-[#111312]">
            <span className="inline-flex items-center gap-1.5">
              <Sun className="h-3.5 w-3.5 text-[#109457]" />
              Brightness
            </span>
            <span className="font-mono">{Math.round(adjustments.brightness * 100)}%</span>
          </div>
          <input
            type="range"
            min={0.5}
            max={1.5}
            step={0.02}
            value={adjustments.brightness}
            onChange={(e) =>
              onChange({ ...adjustments, brightness: parseFloat(e.target.value) })
            }
            className="studio-range w-full"
          />
        </label>

        <label className="block">
          <div className="mb-1.5 flex items-center justify-between text-xs font-bold text-[#111312]">
            <span className="inline-flex items-center gap-1.5">
              <Contrast className="h-3.5 w-3.5 text-[#109457]" />
              Contrast
            </span>
            <span className="font-mono">{Math.round(adjustments.contrast * 100)}%</span>
          </div>
          <input
            type="range"
            min={0.5}
            max={1.5}
            step={0.02}
            value={adjustments.contrast}
            onChange={(e) =>
              onChange({ ...adjustments, contrast: parseFloat(e.target.value) })
            }
            className="studio-range w-full"
          />
        </label>

        <label className="block">
          <div className="mb-1.5 flex items-center justify-between text-xs font-bold text-[#111312]">
            <span className="inline-flex items-center gap-1.5">
              <ZoomIn className="h-3.5 w-3.5 text-[#109457]" />
              Zoom
            </span>
            <span className="font-mono">{adjustments.zoom.toFixed(2)}×</span>
          </div>
          <input
            type="range"
            min={0.85}
            max={2.0}
            step={0.05}
            value={adjustments.zoom}
            onChange={(e) =>
              onChange({ ...adjustments, zoom: parseFloat(e.target.value) })
            }
            className="studio-range w-full"
          />
        </label>

        <div className="flex items-center justify-between rounded-xl border-2 border-[#111312] bg-[#E8ECE9] px-3.5 py-2.5">
          <div className="flex items-center gap-2">
            <FlipHorizontal2 className="h-4 w-4 text-[#109457]" />
            <div>
              <span className="block text-xs font-bold text-[#111312]">
                Mirror / Flip Photo
              </span>
              <span className="block text-[11px] text-[#4B554F]">
                {adjustments.mirror ? "Mirrored reflection" : "Natural orientation"}
              </span>
            </div>
          </div>
          <button
            type="button"
            onClick={() => onChange({ ...adjustments, mirror: !adjustments.mirror })}
            aria-pressed={adjustments.mirror}
            className={`rounded-full border border-[#111312] px-3 py-1 text-xs font-bold transition-colors ${
              adjustments.mirror
                ? "bg-[#109457] text-[#F4F7F5]"
                : "bg-[#F4F7F5] text-[#111312]"
            }`}
          >
            {adjustments.mirror ? "Flipped" : "Normal"}
          </button>
        </div>
      </div>

      {/* Export & Retake Actions */}
      <div className="mt-1 grid grid-cols-2 gap-2.5">
        <button
          type="button"
          disabled={isExporting}
          onClick={() => onDownloadLocal("png")}
          className="inline-flex items-center justify-center gap-2 rounded-full border-2 border-[#111312] bg-[#111312] px-4 py-2.5 text-sm font-bold text-[#F4F7F5] shadow-[2px_2px_0px_#109457] transition-all hover:bg-[#232725] disabled:opacity-50"
        >
          <Download className="h-4 w-4 text-[#6EE7B7]" />
          Download PNG
        </button>

        <button
          type="button"
          disabled={isExporting}
          onClick={() => onDownloadLocal("jpeg")}
          className="inline-flex items-center justify-center gap-2 rounded-full border-2 border-[#111312] bg-[#109457] px-4 py-2.5 text-sm font-bold text-[#F4F7F5] shadow-[2px_2px_0px_#111312] transition-all hover:bg-[#14A863] disabled:opacity-50"
        >
          <Download className="h-4 w-4" />
          Download JPEG
        </button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#111312]/20 pt-3">
        <button
          type="button"
          onClick={onRetake}
          className="inline-flex items-center gap-1.5 rounded-full border-2 border-[#111312] bg-[#E8ECE9] px-4 py-1.5 text-xs font-bold text-[#111312] transition-colors hover:bg-[#D7DDD9]"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Retake Photo
        </button>

        {backendOnline && (
          <button
            type="button"
            disabled={isExporting}
            onClick={() => onDownloadViaBackend("png")}
            title="Optional: render using Python FastAPI + Pillow"
            className="inline-flex items-center gap-1.5 rounded-full border border-[#111312] bg-[#F4F7F5] px-3 py-1.5 text-xs font-bold text-[#111312] transition-colors hover:bg-[#D7DDD9]"
          >
            <Server className="h-3.5 w-3.5 text-[#109457]" />
            Server Render (Pillow)
          </button>
        )}
      </div>
    </div>
  );
}
