"use client";

import React from "react";
import { Maximize2, Minimize2, ShieldCheck } from "lucide-react";

interface HeaderProps {
  activeNav: "home" | "frames" | "about";
  onNavigate: (section: "home" | "frames" | "about") => void;
  isFullscreen: boolean;
  onToggleFullscreen: () => void;
  backendOnline: boolean;
}

export function Header({
  activeNav,
  onNavigate,
  isFullscreen,
  onToggleFullscreen,
  backendOnline,
}: HeaderProps) {
  return (
    <header className="sticky top-0 z-40 border-b-2 border-[#111312] bg-[#109457]/95 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-[1440px] items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Graphic Poster Logo Badge */}
        <button
          type="button"
          onClick={() => onNavigate("home")}
          className="flex items-center gap-2.5 text-left transition-transform hover:-translate-y-0.5"
        >
          <div className="flex flex-col overflow-hidden rounded-lg border-2 border-[#111312] bg-[#E8ECE9] shadow-[2px_2px_0px_#111312]">
            <span className="px-2 py-0.5 font-display text-xs font-extrabold tracking-tight text-[#111312] uppercase">
              MIRROR
            </span>
            <span className="border-t-2 border-[#111312] bg-[#14A863] px-2 py-0.5 font-mono text-[9px] font-bold tracking-widest text-[#111312] uppercase">
              STUDIO
            </span>
          </div>
          <div className="hidden sm:block">
            <span className="font-display block text-base font-bold tracking-tight text-[#F4F7F5]">
              Mirror Studio*
            </span>
            <span className="block font-mono text-[10px] font-semibold tracking-wider text-[#D1FAE5] uppercase">
              140+ Frames · Live Booth
            </span>
          </div>
        </button>

        {/* Pill Navigation */}
        <nav aria-label="Primary navigation" className="flex items-center gap-1.5 sm:gap-2">
          {(
            [
              { id: "home", label: "Home" },
              { id: "frames", label: "Frames" },
              { id: "about", label: "About" },
            ] as const
          ).map((item) => {
            const isActive = activeNav === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onNavigate(item.id)}
                className={`rounded-full border-2 border-[#111312] px-3.5 py-1 text-xs font-bold uppercase tracking-wide transition-all sm:text-sm ${
                  isActive
                    ? "bg-[#E8ECE9] text-[#111312] shadow-[2px_2px_0px_#111312]"
                    : "bg-[#0D7E4A] text-[#F4F7F5] hover:bg-[#14A863]"
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </nav>

        {/* Right Utility Actions */}
        <div className="flex items-center gap-2.5">
          <div
            title={
              backendOnline
                ? "FastAPI backend connected (optional server export available)"
                : "Running 100% locally in browser"
            }
            className="hidden items-center gap-1.5 rounded-full border-2 border-[#111312] bg-[#E8ECE9] px-3 py-1 text-xs font-bold text-[#111312] shadow-[2px_2px_0px_#111312] md:flex"
          >
            <ShieldCheck className="h-3.5 w-3.5 text-[#109457]" />
            <span className="font-mono text-[11px] uppercase">Private · Local</span>
            {backendOnline && (
              <span
                className="ml-1 inline-block h-2 w-2 rounded-full border border-[#111312] bg-[#14A863]"
                aria-label="FastAPI API online"
              />
            )}
          </div>

          <button
            type="button"
            onClick={onToggleFullscreen}
            aria-label={isFullscreen ? "Exit fullscreen" : "Enter fullscreen"}
            title={isFullscreen ? "Exit Fullscreen" : "Fullscreen Mode"}
            className="flex h-9 w-9 items-center justify-center rounded-full border-2 border-[#111312] bg-[#E8ECE9] text-[#111312] shadow-[2px_2px_0px_#111312] transition-all hover:bg-[#F4F7F5] active:translate-x-[1px] active:translate-y-[1px]"
          >
            {isFullscreen ? (
              <Minimize2 className="h-4 w-4" />
            ) : (
              <Maximize2 className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
