"use client";

import React from "react";
import { Download, Image as ImageIcon, RefreshCw, Trash2, X } from "lucide-react";
import type { CapturedPhoto, PhotoAdjustments } from "@/types";
import { PhotoEditor } from "./PhotoEditor";

interface PhotoPreviewProps {
  photos: CapturedPhoto[];
  activePhoto: CapturedPhoto | null;
  isExporting: boolean;
  backendOnline: boolean;
  onSelectPhoto: (photo: CapturedPhoto) => void;
  onClosePreview: () => void;
  onUpdateAdjustments: (next: PhotoAdjustments) => void;
  onResetAdjustments: () => void;
  onRetake: () => void;
  onDeletePhoto: (id: string) => void;
  onDownloadLocal: (format: "png" | "jpeg", photo?: CapturedPhoto) => void;
  onDownloadViaBackend: (format: "png" | "jpeg") => void;
}

export function PhotoPreview({
  photos,
  activePhoto,
  isExporting,
  backendOnline,
  onSelectPhoto,
  onClosePreview,
  onUpdateAdjustments,
  onResetAdjustments,
  onRetake,
  onDeletePhoto,
  onDownloadLocal,
  onDownloadViaBackend,
}: PhotoPreviewProps) {
  return (
    <section
      aria-label="Captured Photographs"
      className="mt-6 space-y-6"
    >
      {/* Active Captured Photo Studio Preview & Editor */}
      {activePhoto && (
        <div className="poster-card rounded-2xl p-4 sm:p-6">
          <div className="mb-4 flex items-center justify-between border-b border-[#111312]/20 pb-3">
            <div>
              <span className="rounded-full border border-[#111312] bg-[#109457] px-2.5 py-0.5 font-mono text-[10px] font-bold tracking-wider text-[#F4F7F5] uppercase">
                Captured Studio Preview
              </span>
              <h2 className="mt-1.5 font-display text-xl font-extrabold text-[#111312] uppercase">
                {activePhoto.frameName}
              </h2>
            </div>
            <button
              type="button"
              onClick={onClosePreview}
              aria-label="Close photo preview"
              className="flex h-9 w-9 items-center justify-center rounded-full border-2 border-[#111312] bg-[#F4F7F5] text-[#111312] shadow-[2px_2px_0px_#111312] hover:bg-[#FFFFFF]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <div className="overflow-hidden rounded-xl border-2 border-[#111312] bg-[#141715] p-2 shadow-[3px_3px_0px_#111312]">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={activePhoto.compositeDataUrl}
                  alt={`Captured portrait with ${activePhoto.frameName}`}
                  className="aspect-[4/3] w-full rounded-lg bg-[#141715] object-contain"
                />
              </div>
            </div>

            <div className="lg:col-span-5">
              <PhotoEditor
                adjustments={activePhoto.adjustments}
                isExporting={isExporting}
                backendOnline={backendOnline}
                onChange={onUpdateAdjustments}
                onReset={onResetAdjustments}
                onRetake={onRetake}
                onDownloadLocal={(fmt) => onDownloadLocal(fmt, activePhoto)}
                onDownloadViaBackend={onDownloadViaBackend}
              />
            </div>
          </div>
        </div>
      )}

      {/* Bottom Recently Captured Session Strip */}
      <div className="poster-card rounded-2xl p-4 sm:p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-[#111312]/20 pb-2.5">
          <div className="flex items-center gap-2">
            <ImageIcon className="h-4.5 w-4.5 text-[#109457]" />
            <h3 className="font-display text-base font-extrabold text-[#111312] uppercase">
              Recently Captured Photographs
            </h3>
            <span className="rounded-full border border-[#111312] bg-[#109457] px-2.5 py-0.5 font-mono text-xs font-bold text-[#F4F7F5]">
              {photos.length}
            </span>
          </div>
          <span className="font-mono text-[11px] font-semibold text-[#4B554F] uppercase">
            Session-only · Cleared on tab close
          </span>
        </div>

        {photos.length === 0 ? (
          <div className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-[#111312] bg-[#F4F7F5] py-8 text-center">
            <p className="font-display text-sm font-bold text-[#111312]">
              Your captured portraits will appear here.
            </p>
            <p className="mt-1 text-xs text-[#4B554F]">
              Start your camera, choose any of the 140 mirror frames, and press Capture Photo.
            </p>
          </div>
        ) : (
          <div className="studio-scroll flex gap-4 overflow-x-auto pb-2">
            {photos.map((photo) => {
              const isActive = activePhoto?.id === photo.id;
              return (
                <div
                  key={photo.id}
                  className={`group flex w-60 shrink-0 flex-col overflow-hidden rounded-xl border-2 border-[#111312] bg-[#F4F7F5] transition-all ${
                    isActive
                      ? "ring-2 ring-[#109457] shadow-[4px_4px_0px_#109457]"
                      : "shadow-[3px_3px_0px_#111312]"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => onSelectPhoto(photo)}
                    className="relative aspect-[4/3] w-full overflow-hidden border-b-2 border-[#111312] bg-[#141715]"
                  >
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={photo.compositeDataUrl}
                      alt={photo.frameName}
                      className="h-full w-full object-cover"
                    />
                  </button>
                  <div className="flex items-center justify-between gap-2 p-2.5">
                    <div className="min-w-0">
                      <p className="truncate font-display text-xs font-bold text-[#111312]">
                        {photo.frameName}
                      </p>
                      <p className="font-mono text-[10px] text-[#4B554F]">{photo.capturedAt}</p>
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => onRetake()}
                        title="Retake"
                        className="rounded-lg border border-[#111312] bg-[#E8ECE9] p-1.5 text-[#111312] hover:bg-[#D7DDD9]"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => onDownloadLocal("png", photo)}
                        title="Download PNG"
                        className="rounded-lg border border-[#111312] bg-[#109457] p-1.5 text-[#F4F7F5] hover:bg-[#14A863]"
                      >
                        <Download className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => onDeletePhoto(photo.id)}
                        title="Remove from session"
                        className="rounded-lg border border-[#111312] bg-[#E8ECE9] p-1.5 text-[#4B554F] hover:text-rose-600"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}
