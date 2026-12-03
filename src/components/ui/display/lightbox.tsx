"use client";

import Image from "next/image";
import {
  type ReactNode,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import { createPortal } from "react-dom";
import { CloseIcon } from "@/components/icons/material/close";
import { ClipPauseButton } from "@/components/ui/controls/clip-pause-button";
import { useFocusTrap } from "@/lib/utils/focus-trap";

/** A looping clip, shown as the render of the current theme. Its paused state belongs to the figure that opens it,
 *  so a pause made here holds after the Lightbox closes. */
export interface LightboxClip {
  video: string;
  poster: string;
  paused: boolean;
  onPausedChange: (paused: boolean) => void;
  onOpenChange: (open: boolean) => void;
}

/** A landscape drawing of the same image for wider screens: the Lightbox shows whichever the page is showing. */
export interface LightboxWide {
  src: string;
  media: string;
}

type LightboxMedia =
  | { src: string; wide?: LightboxWide; clip?: never }
  | { clip: LightboxClip; src?: never; wide?: never };

type LightboxTriggerProps = LightboxMedia & {
  alt: string;
  caption?: string;
  /** The media box the reader clicks to open the full-size view. */
  children: ReactNode;
};

const TRIGGER =
  "block w-full cursor-zoom-in rounded-[var(--radius-md)] text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--focus-ring)]";
// A clip's trigger fills a box that clips its overflow, so its focus ring is drawn inside the edge.
const CLIP_TRIGGER =
  "block h-full w-full cursor-zoom-in rounded-[var(--radius-md)] text-left focus-visible:outline-2 focus-visible:-outline-offset-4 focus-visible:outline-[var(--focus-ring)]";

export function LightboxTrigger({
  src,
  wide,
  clip,
  alt,
  caption,
  children,
}: LightboxTriggerProps) {
  const [open, setOpen] = useState(false);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const setOpenState = (next: boolean) => {
    setOpen(next);
    clip?.onOpenChange(next);
  };

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        onClick={() => setOpenState(true)}
        aria-haspopup="dialog"
        className={clip ? CLIP_TRIGGER : TRIGGER}
      >
        <span className="sr-only">View full size: </span>
        {children}
      </button>
      {open &&
        createPortal(
          <LightboxDialog
            src={src}
            wide={wide}
            clip={clip}
            alt={alt}
            caption={caption}
            returnTo={triggerRef}
            onClose={() => setOpenState(false)}
          />,
          document.body,
        )}
    </>
  );
}

// Internal: the trigger has already enforced exactly one of src or clip.
interface LightboxDialogProps {
  src?: string;
  wide?: LightboxWide;
  clip?: LightboxClip;
  alt: string;
  caption?: string;
  returnTo: React.RefObject<HTMLButtonElement | null>;
  onClose: () => void;
}

function LightboxDialog({
  src,
  wide,
  clip,
  alt,
  caption,
  returnTo,
  onClose,
}: LightboxDialogProps) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);

  useFocusTrap(dialogRef, true, returnTo);

  // Reading layout flushes the closed styles, so the opacity transition has a
  // starting frame without waiting on requestAnimationFrame.
  useLayoutEffect(() => {
    dialogRef.current?.getBoundingClientRect();
    setVisible(true);
  }, []);

  useEffect(() => {
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [onClose]);

  return (
    // biome-ignore lint/a11y/useKeyWithClickEvents: Esc and the close button are the keyboard paths; the backdrop click is a pointer shortcut for the same action
    <div
      ref={dialogRef}
      tabIndex={-1}
      role="dialog"
      aria-modal="true"
      aria-label={alt}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
      className={`fixed inset-0 z-[var(--z-lightbox)] flex items-center justify-center bg-[color-mix(in_srgb,var(--surface)_95%,transparent)] px-[var(--spacing-md)] pt-[var(--spacing-3xl)] pb-[var(--spacing-md)] motion-safe:transition-opacity motion-safe:duration-[var(--duration-base)] ${visible ? "opacity-100" : "opacity-0"}`}
    >
      <button
        type="button"
        aria-label="Close"
        onClick={onClose}
        className="absolute top-[var(--spacing-md)] right-[var(--spacing-md)] flex h-11 w-11 cursor-pointer select-none items-center justify-center rounded-[var(--radius-pill)] text-[var(--ink-muted)] hover:bg-[var(--surface-deep)] hover:text-[var(--ink)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--focus-ring)] motion-safe:transition-[color,background-color] motion-safe:duration-[var(--duration-fast)]"
      >
        <CloseIcon size={20} />
      </button>
      <figure className="flex max-h-full min-h-0 max-w-full flex-col items-center gap-[var(--spacing-sm)]">
        {clip ? (
          <LightboxVideo clip={clip} alt={alt} />
        ) : (
          // `contents`, so the image stays the figure's flex item and keeps its sizing
          <picture className="contents">
            {wide && <source media={wide.media} srcSet={wide.src} />}
            <Image
              src={src as string}
              alt={alt}
              unoptimized
              width={0}
              height={0}
              sizes="100vw"
              className="h-auto min-h-0 w-auto max-w-full object-contain"
            />
          </picture>
        )}
        {caption && (
          <figcaption className="body-caption text-center">
            {caption}
          </figcaption>
        )}
      </figure>
    </div>
  );
}

// The poster sizes the clip exactly as an image is sized (natural size up to the viewport); the video covers it.
function LightboxVideo({ clip, alt }: { clip: LightboxClip; alt: string }) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const { paused, onPausedChange } = clip;
  const playOnOpen = useRef(onPausedChange);

  // Opening the Lightbox asks to watch, so it plays once on open unless the reader prefers reduced motion.
  useEffect(() => {
    if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      playOnOpen.current(false);
    }
  }, []);

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;
    if (paused) video.pause();
    else video.play().catch(() => {});
  }, [paused]);

  return (
    <div className="relative flex min-h-0 max-w-full">
      <Image
        src={clip.poster}
        alt=""
        unoptimized
        width={0}
        height={0}
        sizes="100vw"
        className="h-auto min-h-0 w-auto max-w-full object-contain"
      />
      <video
        ref={videoRef}
        src={clip.video}
        aria-label={alt}
        muted
        loop
        playsInline
        className="absolute inset-0 h-full w-full object-contain"
      />
      <ClipPauseButton
        paused={paused}
        onToggle={() => onPausedChange(!paused)}
        className="absolute right-[var(--spacing-md)] bottom-[var(--spacing-md)]"
      />
    </div>
  );
}
