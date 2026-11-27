"use client";

import React from "react";
import { Camera, CameraOff, Lock, RefreshCw, Sparkles } from "lucide-react";
import type { CameraStatus, FrameMetadata } from "@/types";

interface CameraPreviewProps {
  videoRef: React.RefObject<HTMLVideoElement | null>;
  cameraStatus: CameraStatus;
  errorMessage: string | null;
  selectedFrame: FrameMetadata;
  isMirrored: boolean;
  countdownValue: number | null;
  showFlash: boolean;
  onStartCamera: () => void;
}

export function CameraPreview({
  videoRef,
  cameraStatus,
  errorMessage,
  selectedFrame,
  isMirrored,
  countdownValue,
  showFlash,
  onStartCamera,
}: CameraPreviewProps) {
  const isLive = cameraStatus === "active";

  return (
    <div className="poster-card relative w-full overflow-hidden rounded-2xl p-3 sm:p-4">
      {/* Poster Top Micro-Header Strip */}
      <div className="mb-2.5 flex items-center justify-between border-b border-[#111312]/20 pb-2 text-[10px] font-bold tracking-wider text-[#111312] uppercase">
        <div className="flex items-center gap-2">
          <span className="rounded-full border border-[#111312] bg-[#109457] px-2 py-0.5 font-mono text-[9px] text-[#F4F7F5]">
            CAM // 01
          </span>
          <span className="font-mono">DESIGN GALLERY · MIRROR STAGE</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="hidden font-mono text-[#4B554F] sm:inline">{"{ LIVE / PREVIEW }"}</span>
          <span className="inline-block h-3 w-3 rounded-full border border-[#111312] bg-[#109457]" />
        </div>
      </div>

      {/* 4:3 Mirror Stage matching 1200x900 SVG frame geometry */}
      <div className="relative aspect-[4/3] w-full overflow-hidden rounded-xl border-2 border-[#111312] bg-[#141715]">
        {/* Live Camera Video */}
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className={`h-full w-full object-cover transition-transform duration-300 ${
            isMirrored ? "-scale-x-100" : "scale-x-100"
          } ${isLive ? "opacity-100" : "opacity-0"}`}
        />

        {/* Idle / Requesting / Error States inside the mirror glass */}
        {!isLive && (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-[#E8ECE9] px-6 text-center text-[#111312]">
            {cameraStatus === "requesting" ? (
              <div className="flex max-w-sm flex-col items-center">
                <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full border-2 border-[#111312] bg-[#109457] text-[#F4F7F5] shadow-[3px_3px_0px_#111312]">
                  <RefreshCw className="h-7 w-7 animate-spin" />
                </div>
                <h2 className="font-display text-xl font-extrabold tracking-tight uppercase">
                  Waiting for Camera Access
                </h2>
                <p className="mt-2 text-sm text-[#4B554F]">
                  Please allow camera access in your browser prompt to turn on the mirror.
                </p>
              </div>
            ) : cameraStatus === "denied" || cameraStatus === "not-found" || cameraStatus === "error" ? (
              <div className="flex max-w-md flex-col items-center">
                <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full border-2 border-[#111312] bg-amber-300 text-[#111312] shadow-[3px_3px_0px_#111312]">
                  {cameraStatus === "denied" ? (
                    <Lock className="h-7 w-7" />
                  ) : (
                    <CameraOff className="h-7 w-7" />
                  )}
                </div>
                <h2 className="font-display text-xl font-extrabold tracking-tight uppercase">
                  {cameraStatus === "denied"
                    ? "Camera Permission Needed"
                    : cameraStatus === "not-found"
                    ? "No Camera Detected"
                    : "Camera Unavailable"}
                </h2>
                <p className="mt-2 text-sm leading-relaxed text-[#4B554F]">
                  {errorMessage}
                </p>
                <button
                  type="button"
                  onClick={onStartCamera}
                  className="mt-5 inline-flex items-center gap-2 rounded-full border-2 border-[#111312] bg-[#109457] px-6 py-2.5 text-sm font-bold text-[#F4F7F5] shadow-[3px_3px_0px_#111312] transition-all hover:bg-[#14A863]"
                >
                  <RefreshCw className="h-4 w-4" />
                  Try Again
                </button>
              </div>
            ) : (
              <div className="flex max-w-md flex-col items-center">
                <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full border-2 border-[#111312] bg-[#109457] text-[#F4F7F5] shadow-[3px_3px_0px_#111312]">
                  <Sparkles className="h-7 w-7" />
                </div>
                <h2 className="font-display text-2xl font-extrabold tracking-tight uppercase">
                  Ready For Your Reflection*
                </h2>
                <p className="mt-2 text-sm leading-relaxed text-[#4B554F]">
                  Start your camera to preview <span className="font-bold text-[#111312]">{selectedFrame.name}</span> live. Your video stays 100% private in your browser.
                </p>
                <button
                  type="button"
                  onClick={onStartCamera}
                  className="mt-6 inline-flex items-center gap-2.5 rounded-full border-2 border-[#111312] bg-[#109457] px-7 py-3 text-sm font-bold text-[#F4F7F5] shadow-[4px_4px_0px_#111312] transition-all hover:-translate-y-0.5 hover:bg-[#14A863] active:translate-x-[2px] active:translate-y-[2px]"
                >
                  <Camera className="h-4.5 w-4.5" />
                  Start Camera
                </button>
              </div>
            )}
          </div>
        )}

        {/* Active Decorative SVG Frame Overlay (always visible around the mirror) */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={selectedFrame.assetPath}
          alt={`${selectedFrame.name} mirror frame overlay`}
          className="pointer-events-none absolute inset-0 h-full w-full select-none object-fill"
        />

        {/* Countdown Overlay */}
        {countdownValue !== null && (
          <div className="pointer-events-none absolute inset-0 z-20 flex items-center justify-center bg-[#111312]/35 backdrop-blur-[1px]">
            <div
              key={countdownValue}
              className="animate-countdown-pulse flex h-28 w-28 items-center justify-center rounded-full border-4 border-[#111312] bg-[#109457] font-display text-6xl font-extrabold text-[#F4F7F5] shadow-[5px_5px_0px_#111312]"
            >
              {countdownValue}
            </div>
          </div>
        )}

        {/* Capture Flash Overlay */}
        {showFlash && (
          <div className="animate-shutter-flash pointer-events-none absolute inset-0 z-30 bg-[#FFFFFF]" />
        )}

        {/* Subtle Live Badge */}
        {isLive && (
          <div className="pointer-events-none absolute bottom-3 left-1/2 z-10 flex -translate-x-1/2 items-center gap-2 rounded-full border border-[#111312] bg-[#E8ECE9]/95 px-3.5 py-1 text-[11px] font-bold text-[#111312] shadow-sm">
            <span className="h-2 w-2 animate-pulse rounded-full bg-[#109457]" />
            <span>{isMirrored ? "MIRRORED LIVE" : "NATURAL LIVE"}</span>
          </div>
        )}
      </div>
    </div>
  );
}
