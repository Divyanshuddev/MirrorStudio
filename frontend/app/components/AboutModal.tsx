"use client";

import React from "react";
import { Camera, Lock, ShieldCheck, Sparkles, X } from "lucide-react";

interface AboutModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function AboutModal({ isOpen, onClose }: AboutModalProps) {
  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="about-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#111312]/65 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="poster-card w-full max-w-xl rounded-2xl p-6 sm:p-8"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 border-b border-[#111312]/20 pb-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl border-2 border-[#111312] bg-[#109457] text-[#F4F7F5] shadow-[2px_2px_0px_#111312]">
              <Sparkles className="h-5 w-5" />
            </span>
            <div>
              <h2 id="about-title" className="font-display text-xl font-extrabold text-[#111312] uppercase">
                About Mirror Studio*
              </h2>
              <p className="font-mono text-xs font-semibold text-[#4B554F]">
                PRIVACY-FIRST VIRTUAL SMART MIRROR
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close about dialog"
            className="flex h-9 w-9 items-center justify-center rounded-full border-2 border-[#111312] bg-[#F4F7F5] text-[#111312] hover:bg-[#FFFFFF]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-5 space-y-4 text-sm leading-relaxed text-[#2C332F]">
          <p>
            Mirror Studio brings together <strong className="text-[#111312]">153 bespoke decorative mirror frames</strong> across 15 curated collections — including Social Media, Classic Wooden, Luxury Gold, Minimal Modern, Floral, Vintage, Royal Ornamental, Neon, Cute Pastel, Festive, Artistic, Anime, Cartoon, TV Shows, and Marvel &amp; Hero designs.
          </p>

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-xl border-2 border-[#111312] bg-[#F4F7F5] p-4 shadow-[2px_2px_0px_#111312]">
              <div className="mb-1.5 flex items-center gap-2 font-display text-sm font-bold text-[#111312]">
                <ShieldCheck className="h-4 w-4 text-[#109457]" />
                Zero Server Storage
              </div>
              <p className="text-xs text-[#4B554F]">
                Your live camera stream and captured photos stay inside your browser memory and are processed locally with the HTML Canvas API. Nothing is ever saved or uploaded unless you explicitly use the optional server export.
              </p>
            </div>

            <div className="rounded-xl border-2 border-[#111312] bg-[#F4F7F5] p-4 shadow-[2px_2px_0px_#111312]">
              <div className="mb-1.5 flex items-center gap-2 font-display text-sm font-bold text-[#111312]">
                <Camera className="h-4 w-4 text-[#109457]" />
                Camera Orientation
              </div>
              <p className="text-xs text-[#4B554F]">
                Live previews are mirrored by default like a real vanity mirror, while captured shots save in natural photo orientation — and can be flipped anytime in the Photo Editor.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 rounded-xl border-2 border-[#111312] bg-[#109457]/15 px-4 py-3 text-xs font-semibold text-[#111312]">
            <Lock className="h-4 w-4 shrink-0 text-[#109457]" />
            <span>
              No accounts, no login, and no tracking. Only your favorite frame IDs and timer preference are saved in local browser storage.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
