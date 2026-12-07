"use client";

import Image from "next/image";
import {
  createContext,
  type ReactNode,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import { ClipPauseButton } from "@/components/ui/controls/clip-pause-button";

// Half the figure in view, as DESIGN.md → Motion Principles → Diagram motion has it.
const IN_VIEW = 0.5;

interface Playing {
  src: string;
  /** Changes on every start, so each start loads the twin afresh and its play begins from the first frame. */
  run: number;
}

const DiagramMotionContext = createContext<Playing | null>(null);

// A diagram's animated twin (DESIGN.md → Diagram). The static diagram is always rendered and is what a reader sees at
// first paint, under reduced motion, while paused and out of view; the twin covers it only while it plays.
export function DiagramMotion({
  motionSrc,
  children,
}: {
  motionSrc: string;
  children: ReactNode;
}) {
  const rootRef = useRef<HTMLDivElement>(null);
  const [inView, setInView] = useState(false);
  // null until mounted: a reader who prefers reduced motion never gets the twin or its control.
  const [reducedMotion, setReducedMotion] = useState<boolean | null>(null);
  const [paused, setPaused] = useState(false);
  const [run, setRun] = useState(0);

  useEffect(() => {
    setReducedMotion(
      window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    );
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

  const playing = reducedMotion === false && inView && !paused;

  useEffect(() => {
    if (playing) setRun((previous) => previous + 1);
  }, [playing]);

  return (
    <DiagramMotionContext.Provider
      value={playing ? { src: motionSrc, run } : null}
    >
      <div ref={rootRef} className="group relative">
        {children}
        {reducedMotion === false && (
          <ClipPauseButton
            paused={paused}
            onToggle={() => setPaused(!paused)}
            label="diagram"
            // Hidden at rest; shown on hover (pointer devices only), on its own focus and while paused. Pointer events
            // follow, so an invisible button never takes a tap.
            className={`absolute right-[var(--spacing-md)] bottom-[var(--spacing-md)] ${paused ? "opacity-100" : "pointer-events-none opacity-0 group-hover:pointer-events-auto group-hover:opacity-100 focus-visible:pointer-events-auto focus-visible:opacity-100"}`}
          />
        )}
      </div>
    </DiagramMotionContext.Provider>
  );
}

// Rendered inside the diagram's own box, over the static image, so it takes the box's clip and corners.
export function DiagramMotionLayer() {
  const playing = useContext(DiagramMotionContext);
  if (!playing) return null;
  return (
    <Image
      key={playing.run}
      src={`${playing.src}?run=${playing.run}`}
      alt=""
      aria-hidden
      fill
      unoptimized
      className="bg-[var(--surface-deep)] object-contain"
    />
  );
}
