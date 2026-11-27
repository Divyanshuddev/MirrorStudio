"use client";

import React from "react";
import { Check, Heart } from "lucide-react";
import type { FrameMetadata } from "@/types";

interface FrameCardProps {
  frame: FrameMetadata;
  isSelected: boolean;
  isFavorite: boolean;
  onSelect: (frame: FrameMetadata) => void;
  onToggleFavorite: (frameId: string) => void;
}

export const FrameCard = React.memo(function FrameCard({
  frame,
  isSelected,
  isFavorite,
  onSelect,
  onToggleFavorite,
}: FrameCardProps) {
  return (
    <div
      className={`group relative flex w-44 shrink-0 flex-col overflow-hidden rounded-xl border-2 border-[#111312] bg-[#F4F7F5] transition-all duration-150 lg:w-auto ${
        isSelected
          ? "ring-2 ring-[#109457] shadow-[4px_4px_0px_#109457]"
          : "shadow-[2px_2px_0px_#111312] hover:-translate-y-0.5 hover:shadow-[4px_4px_0px_#111312]"
      }`}
    >
      {/* Thumbnail preview clickable button */}
      <button
        type="button"
        onClick={() => onSelect(frame)}
        className="relative aspect-[4/3] w-full overflow-hidden border-b-2 border-[#111312] bg-[#DFE5E1] text-left focus:outline-none"
        aria-label={`Select ${frame.name} frame`}
      >
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={frame.thumbnailPath}
          alt={frame.name}
          loading="lazy"
          decoding="async"
          className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
        />

        {isSelected && (
          <span className="absolute top-2 left-2 inline-flex items-center gap-1 rounded-full border border-[#111312] bg-[#109457] px-2 py-0.5 text-[10px] font-bold text-[#F4F7F5] shadow-xs">
            <Check className="h-3 w-3" />
            Active
          </span>
        )}
      </button>

      {/* Favorite Button */}
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          onToggleFavorite(frame.id);
        }}
        aria-label={isFavorite ? `Remove ${frame.name} from favorites` : `Save ${frame.name} to favorites`}
        className={`absolute top-2 right-2 flex h-7 w-7 items-center justify-center rounded-full border border-[#111312] transition-all ${
          isFavorite
            ? "bg-[#F4F7F5] text-rose-500 shadow-xs"
            : "bg-[#F4F7F5]/90 text-[#111312] opacity-95 hover:bg-[#FFFFFF] lg:opacity-0 lg:group-hover:opacity-100"
        }`}
      >
        <Heart className={`h-3.5 w-3.5 ${isFavorite ? "fill-rose-500" : ""}`} />
      </button>

      {/* Metadata footer */}
      <button
        type="button"
        onClick={() => onSelect(frame)}
        className="flex flex-1 flex-col justify-between p-2.5 text-left"
      >
        <span className="line-clamp-1 font-display text-xs font-bold text-[#111312] sm:text-[13px]">
          {frame.name}
        </span>
        <div className="mt-1 flex items-center justify-between gap-1">
          <span className="line-clamp-1 font-mono text-[10px] font-semibold text-[#4B554F] uppercase">
            {frame.categoryLabel}
          </span>
          <span
            className="h-2.5 w-2.5 shrink-0 rounded-full border border-[#111312]"
            style={{ backgroundColor: frame.accentColor }}
          />
        </div>
      </button>
    </div>
  );
});
