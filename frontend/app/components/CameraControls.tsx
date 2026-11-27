"use client";

import React from "react";
import {
  Camera,
  CameraOff,
  FlipHorizontal2,
  SwitchCamera,
  Timer,
  Aperture,
} from "lucide-react";
import type { CameraDeviceInfo, CameraStatus } from "@/types";

interface CameraControlsProps {
  cameraStatus: CameraStatus;
  isMirrored: boolean;
  countdownSeconds: 0 | 3 | 5;
  isCountingDown: boolean;
  devices: CameraDeviceInfo[];
  canSwitchCamera: boolean;
  onStartCamera: () => void;
  onStopCamera: () => void;
  onToggleMirror: () => void;
  onSwitchCamera: () => void;
  onCycleCountdown: () => void;
  onCapture: () => void;
}

export function CameraControls({
  cameraStatus,
  isMirrored,
  countdownSeconds,
  isCountingDown,
  devices,
  canSwitchCamera,
  onStartCamera,
  onStopCamera,
  onToggleMirror,
  onSwitchCamera,
  onCycleCountdown,
  onCapture,
}: CameraControlsProps) {
  const isLive = cameraStatus === "active";

  return (
    <div className="poster-card mt-4 flex flex-col gap-3 rounded-2xl p-3.5 sm:flex-row sm:items-center sm:justify-between sm:p-4">
      {/* Left: Camera Power & Optics Controls */}
      <div className="flex flex-wrap items-center gap-2">
        {isLive ? (
          <button
            type="button"
            onClick={onStopCamera}
            className="inline-flex items-center gap-2 rounded-full border-2 border-[#111312] bg-[#F4F7F5] px-4 py-2 text-xs font-bold text-[#111312] shadow-[2px_2px_0px_#111312] transition-all hover:bg-rose-100 sm:text-sm"
          >
            <CameraOff className="h-4 w-4 text-rose-600" />
            Stop Camera
          </button>
        ) : (
          <button
            type="button"
            onClick={onStartCamera}
            disabled={cameraStatus === "requesting"}
            className="inline-flex items-center gap-2 rounded-full border-2 border-[#111312] bg-[#111312] px-4 py-2 text-xs font-bold text-[#F4F7F5] shadow-[2px_2px_0px_#109457] transition-all hover:bg-[#232725] disabled:opacity-50 sm:text-sm"
          >
            <Camera className="h-4 w-4 text-[#6EE7B7]" />
            {cameraStatus === "requesting" ? "Starting..." : "Start Camera"}
          </button>
        )}

        <button
          type="button"
          onClick={onToggleMirror}
          aria-pressed={isMirrored}
          title="Flip live mirror reflection horizontally"
          className={`inline-flex items-center gap-1.5 rounded-full border-2 border-[#111312] px-3.5 py-2 text-xs font-bold transition-all sm:text-sm ${
            isMirrored
              ? "bg-[#109457] text-[#F4F7F5] shadow-[2px_2px_0px_#111312]"
              : "bg-[#F4F7F5] text-[#111312] hover:bg-[#D7DDD9]"
          }`}
        >
          <FlipHorizontal2 className="h-4 w-4" />
          <span className="hidden sm:inline">Flip Mirror</span>
        </button>

        {canSwitchCamera && (
          <button
            type="button"
            onClick={onSwitchCamera}
            disabled={!isLive}
            title={
              devices.length > 1
                ? `Switch between ${devices.length} cameras`
                : "Switch front/back camera"
            }
            className="inline-flex items-center gap-1.5 rounded-full border-2 border-[#111312] bg-[#F4F7F5] px-3.5 py-2 text-xs font-bold text-[#111312] transition-all hover:bg-[#D7DDD9] disabled:cursor-not-allowed disabled:opacity-45 sm:text-sm"
          >
            <SwitchCamera className="h-4 w-4" />
            <span className="hidden sm:inline">Switch</span>
          </button>
        )}

        <button
          type="button"
          onClick={onCycleCountdown}
          title="Toggle capture countdown timer"
          className="inline-flex items-center gap-1.5 rounded-full border-2 border-[#111312] bg-[#F4F7F5] px-3.5 py-2 text-xs font-bold text-[#111312] transition-all hover:bg-[#D7DDD9] sm:text-sm"
        >
          <Timer className="h-4 w-4 text-[#109457]" />
          <span>{countdownSeconds === 0 ? "Instant" : `${countdownSeconds}s`}</span>
        </button>
      </div>

      {/* Right: Primary Capture Shutter CTA */}
      <button
        type="button"
        onClick={onCapture}
        disabled={!isLive || isCountingDown}
        className="inline-flex items-center justify-center gap-2 rounded-full border-2 border-[#111312] bg-[#109457] px-6 py-2.5 text-sm font-extrabold text-[#F4F7F5] shadow-[3px_3px_0px_#111312] transition-all hover:-translate-y-0.5 hover:bg-[#14A863] active:translate-x-[2px] active:translate-y-[2px] disabled:cursor-not-allowed disabled:opacity-45"
      >
        <Aperture className={`h-4.5 w-4.5 ${isCountingDown ? "animate-spin" : ""}`} />
        {isCountingDown ? "Pose Ready..." : "Capture Photo"}
      </button>
    </div>
  );
}
