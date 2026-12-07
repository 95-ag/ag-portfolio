"use client";

import { PauseIcon } from "@/components/icons/material/pause";
import { PlayArrowIcon } from "@/components/icons/material/play-arrow";

interface ClipPauseButtonProps {
  paused: boolean;
  onToggle: () => void;
  /** What plays, for the accessible name: "Pause clip" / "Play clip". */
  label?: string;
  /** Placement and visibility, which differ between a figure and the Lightbox. */
  className: string;
}

// The frosted Play / Pause circle looping media carries (DESIGN.md → ScreenFigure, Backdrop-Blur Carve-out).
export function ClipPauseButton({
  paused,
  onToggle,
  label = "clip",
  className,
}: ClipPauseButtonProps) {
  return (
    <button
      type="button"
      aria-label={`${paused ? "Play" : "Pause"} ${label}`}
      onClick={onToggle}
      className={`surface-glass flex h-11 w-11 cursor-pointer items-center justify-center rounded-full text-[var(--ink-muted)] transition-[opacity,color,border-color] duration-[var(--duration-base)] hover:border-[var(--hairline-strong)] hover:text-[var(--ink)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--focus-ring)] xl:h-12 xl:w-12 ${className}`}
    >
      {paused ? <PlayArrowIcon size={20} /> : <PauseIcon size={20} />}
    </button>
  );
}
