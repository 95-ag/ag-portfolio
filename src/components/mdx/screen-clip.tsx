"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { ClipPauseButton } from "@/components/ui/controls/clip-pause-button";
import { LightboxTrigger } from "@/components/ui/display/lightbox";

interface ScreenClipProps {
  video: string;
  poster: string;
  videoDark: string;
  posterDark: string;
  // The recording alone, for the Lightbox on an upright window (DESIGN.md → ScreenFigure).
  screen?: { video: string; poster: string };
  alt: string;
  caption?: string;
}

type Theme = "light" | "dark";

// The site theme as the page paints it. The design-system preview toggle sets `data-theme` itself, so this reads the
// attribute rather than the theme provider's state.
function subscribeTheme(onChange: () => void) {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });
  return () => observer.disconnect();
}
const readTheme = (): Theme =>
  document.documentElement.dataset.theme === "dark" ? "dark" : "light";
const serverTheme = (): Theme => "light";

const UPRIGHT = "(orientation: portrait)";
function subscribeUpright(onChange: () => void) {
  const query = window.matchMedia(UPRIGHT);
  query.addEventListener("change", onChange);
  return () => query.removeEventListener("change", onChange);
}
const readUpright = () => window.matchMedia(UPRIGHT).matches;
const serverUpright = () => false;

// Half the box in view, as DESIGN.md → Motion Principles → Clip motion has it.
const IN_VIEW = 0.5;

// A baked clip that loops while in view (DESIGN.md → ScreenFigure). Both theme renders stay in the markup; only the
// current theme's plays. Each poster is its wrapper's background, so the hidden theme's poster is never fetched.
export function ScreenClip({
  video,
  poster,
  videoDark,
  posterDark,
  screen,
  alt,
  caption,
}: ScreenClipProps) {
  const theme = useSyncExternalStore(subscribeTheme, readTheme, serverTheme);
  const upright = useSyncExternalStore(
    subscribeUpright,
    readUpright,
    serverUpright,
  );
  const rootRef = useRef<HTMLDivElement>(null);
  const videoRefs = useRef<Record<Theme, HTMLVideoElement | null>>({
    light: null,
    dark: null,
  });
  const [inView, setInView] = useState(false);
  // null until mounted: a reader who prefers reduced motion starts paused, everyone else playing.
  const [paused, setPaused] = useState<boolean | null>(null);
  const [lightboxOpen, setLightboxOpen] = useState(false);

  useEffect(() => {
    setPaused(window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }, []);

  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const observer = new IntersectionObserver(
      ([entry]) => setInView(entry.intersectionRatio >= IN_VIEW),
      { threshold: [0, IN_VIEW, 1] },
    );
    observer.observe(root);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const playing = inView && paused === false && !lightboxOpen;
    for (const [key, element] of Object.entries(videoRefs.current)) {
      if (!element) continue;
      if (playing && key === theme) element.play().catch(() => {});
      else element.pause();
    }
  }, [inView, paused, lightboxOpen, theme]);

  const renders = [
    {
      key: "light" as const,
      src: video,
      still: poster,
      show: "block [[data-theme=dark]_&]:hidden",
    },
    {
      key: "dark" as const,
      src: videoDark,
      still: posterDark,
      show: "hidden [[data-theme=dark]_&]:block",
    },
  ];
  const current = theme === "dark" ? renders[1] : renders[0];
  const opened =
    upright && screen ? screen : { video: current.src, poster: current.still };

  return (
    <div ref={rootRef} className="group absolute inset-0">
      <LightboxTrigger
        clip={{
          video: opened.video,
          poster: opened.poster,
          paused: paused ?? false,
          onPausedChange: setPaused,
          onOpenChange: setLightboxOpen,
        }}
        alt={alt}
        caption={caption}
      >
        {renders.map(({ key, src, still, show }) => (
          <span
            key={key}
            data-clip-render
            className={`${show} absolute inset-0 bg-cover bg-center`}
            style={{ backgroundImage: `url(${still})` }}
          >
            <video
              ref={(element) => {
                videoRefs.current[key] = element;
              }}
              src={src}
              aria-label={alt}
              muted
              loop
              playsInline
              preload="none"
              className="absolute inset-0 h-full w-full object-cover"
            />
          </span>
        ))}
      </LightboxTrigger>
      {paused !== null && (
        <ClipPauseButton
          paused={paused}
          onToggle={() => setPaused(!paused)}
          // Hidden at rest; shown on hover (pointer devices only), on its own focus and while paused. Pointer events
          // follow, so an invisible button never takes a tap.
          className={`absolute right-[var(--spacing-md)] bottom-[var(--spacing-md)] ${paused ? "opacity-100" : "pointer-events-none opacity-0 group-hover:pointer-events-auto group-hover:opacity-100 focus-visible:pointer-events-auto focus-visible:opacity-100"}`}
        />
      )}
    </div>
  );
}
