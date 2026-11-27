"use client";

import React, { useMemo } from "react";
import { Heart, Search, Sparkles, X } from "lucide-react";
import type { CategoryInfo, FrameCategoryId, FrameMetadata } from "@/types";
import { FrameCard } from "./FrameCard";

interface FrameGalleryProps {
  frames: FrameMetadata[];
  categories: CategoryInfo[];
  selectedFrame: FrameMetadata;
  activeCategory: FrameCategoryId;
  searchQuery: string;
  favoriteIds: string[];
  onSelectFrame: (frame: FrameMetadata) => void;
  onSelectCategory: (category: FrameCategoryId) => void;
  onSearchChange: (q: string) => void;
  onToggleFavorite: (frameId: string) => void;
}

export function FrameGallery({
  frames,
  categories,
  selectedFrame,
  activeCategory,
  searchQuery,
  favoriteIds,
  onSelectFrame,
  onSelectCategory,
  onSearchChange,
  onToggleFavorite,
}: FrameGalleryProps) {
  const favoriteSet = useMemo(() => new Set(favoriteIds), [favoriteIds]);

  const filteredFrames = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return frames.filter((frame) => {
      if (activeCategory === "favorites" && !favoriteSet.has(frame.id)) {
        return false;
      }
      if (
        activeCategory !== "all" &&
        activeCategory !== "favorites" &&
        frame.category !== activeCategory
      ) {
        return false;
      }
      if (!q) return true;
      return (
        frame.name.toLowerCase().includes(q) ||
        frame.description.toLowerCase().includes(q) ||
        frame.categoryLabel.toLowerCase().includes(q) ||
        frame.styleTag.toLowerCase().includes(q)
      );
    });
  }, [frames, activeCategory, searchQuery, favoriteSet]);

  const isSelectedFavorite = favoriteSet.has(selectedFrame.id);

  return (
    <section
      id="frames-gallery"
      aria-label="Mirror Frame Gallery"
      className="poster-card flex h-full flex-col rounded-2xl p-4 sm:p-5"
    >
      {/* Poster Section Header */}
      <div className="mb-3 flex items-center justify-between border-b border-[#111312]/20 pb-2 text-[10px] font-bold tracking-wider text-[#111312] uppercase">
        <span className="font-mono">{"{ FRAME / COLLECTION }"}</span>
        <span className="rounded-full border border-[#111312] bg-[#109457] px-2 py-0.5 font-mono text-[9px] text-[#F4F7F5]">
          {frames.length} DESIGNS
        </span>
      </div>

      {/* Active Frame Banner */}
      <div className="mb-4 flex items-center justify-between gap-3 rounded-xl border-2 border-[#111312] bg-[#F4F7F5] p-3 shadow-[3px_3px_0px_#111312]">
        <div className="flex min-w-0 items-center gap-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={selectedFrame.thumbnailPath}
            alt={selectedFrame.name}
            className="h-12 w-16 shrink-0 rounded-lg border border-[#111312] object-cover"
          />
          <div className="min-w-0">
            <div className="flex items-center gap-1.5 font-mono text-[10px] font-bold tracking-wider text-[#109457] uppercase">
              <Sparkles className="h-3 w-3" />
              Selected Frame*
            </div>
            <h2 className="truncate font-display text-sm font-extrabold text-[#111312] sm:text-base">
              {selectedFrame.name}
            </h2>
            <p className="truncate font-mono text-[11px] font-medium text-[#4B554F]">
              {selectedFrame.categoryLabel} · {selectedFrame.styleTag}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => onToggleFavorite(selectedFrame.id)}
          aria-label="Toggle favorite for selected frame"
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border-2 border-[#111312] bg-[#E8ECE9] text-[#111312] transition-colors hover:bg-[#FFFFFF]"
        >
          <Heart
            className={`h-4 w-4 ${
              isSelectedFavorite ? "fill-rose-500 text-rose-500" : "text-[#111312]"
            }`}
          />
        </button>
      </div>

      {/* Search Bar */}
      <div className="relative mb-3">
        <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-[#4B554F]" />
        <input
          type="search"
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder={`Search ${frames.length} frames (e.g. anime, marvel, gold)...`}
          aria-label="Search mirror frames"
          className="w-full rounded-full border-2 border-[#111312] bg-[#F4F7F5] py-2 pr-9 pl-10 text-sm font-medium text-[#111312] placeholder-[#6B7670] transition-colors focus:bg-[#FFFFFF] focus:outline-none"
        />
        {searchQuery && (
          <button
            type="button"
            onClick={() => onSearchChange("")}
            aria-label="Clear search"
            className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded-full p-1 text-[#111312] hover:bg-[#D7DDD9]"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      {/* Category Filter Pills */}
      <div className="studio-scroll mb-4 flex gap-1.5 overflow-x-auto pb-1.5">
        {categories.map((cat) => {
          const active = activeCategory === cat.id;
          return (
            <button
              key={cat.id}
              type="button"
              onClick={() => onSelectCategory(cat.id)}
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-full border-2 border-[#111312] px-3 py-1 text-xs font-bold transition-all ${
                active
                  ? "bg-[#109457] text-[#F4F7F5] shadow-[2px_2px_0px_#111312]"
                  : "bg-[#F4F7F5] text-[#111312] hover:bg-[#D7DDD9]"
              }`}
            >
              {cat.id === "favorites" && (
                <Heart
                  className={`h-3 w-3 ${
                    active ? "fill-[#F4F7F5] text-[#F4F7F5]" : "text-rose-500"
                  }`}
                />
              )}
              <span>{cat.label}</span>
              <span
                className={`rounded-full border border-[#111312]/30 px-1.5 py-0.5 text-[10px] ${
                  active ? "bg-[#111312]/20 text-[#F4F7F5]" : "bg-[#E8ECE9] text-[#111312]"
                }`}
              >
                {cat.count}
              </span>
            </button>
          );
        })}
      </div>

      {/* Frame Count Subheader */}
      <div className="mb-2.5 flex items-center justify-between font-mono text-[11px] font-semibold text-[#4B554F]">
        <span>
          SHOWING <strong className="text-[#111312]">{filteredFrames.length}</strong>{" "}
          {filteredFrames.length === 1 ? "FRAME" : "FRAMES"}
        </span>
        <span className="lg:hidden">SWIPE →</span>
      </div>

      {/* Frame Grid (Desktop) / Horizontal Scroll Strip (Mobile) */}
      {filteredFrames.length === 0 ? (
        <div className="flex flex-1 flex-col items-center justify-center rounded-xl border-2 border-dashed border-[#111312] bg-[#F4F7F5] px-6 py-12 text-center">
          <p className="font-display text-sm font-bold text-[#111312]">
            No matching frames found
          </p>
          <p className="mt-1 text-xs text-[#4B554F]">
            {activeCategory === "favorites"
              ? "Tap the heart icon on any frame card to save it to your favorites."
              : "Try clearing your search or switching back to All Frames."}
          </p>
          <button
            type="button"
            onClick={() => {
              onSearchChange("");
              onSelectCategory("all");
            }}
            className="mt-4 rounded-full border-2 border-[#111312] bg-[#109457] px-4 py-1.5 text-xs font-bold text-[#F4F7F5] shadow-[2px_2px_0px_#111312]"
          >
            Show All {frames.length} Frames
          </button>
        </div>
      ) : (
        <div className="studio-scroll flex gap-3 overflow-x-auto pb-2 lg:grid lg:max-h-[600px] lg:grid-cols-2 lg:overflow-y-auto lg:pr-1 xl:grid-cols-3">
          {filteredFrames.map((frame) => (
            <FrameCard
              key={frame.id}
              frame={frame}
              isSelected={frame.id === selectedFrame.id}
              isFavorite={favoriteSet.has(frame.id)}
              onSelect={onSelectFrame}
              onToggleFavorite={onToggleFavorite}
            />
          ))}
        </div>
      )}
    </section>
  );
}
