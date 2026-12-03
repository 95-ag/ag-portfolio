import Image from "next/image";
import {
  Children,
  type CSSProperties,
  cloneElement,
  isValidElement,
  type ReactElement,
  type ReactNode,
} from "react";
import { LightboxTrigger } from "@/components/ui/display/lightbox";

type Crop = "whole" | "top" | "bottom";

// Geometry from DESIGN.md → ScreenFigure, in container units of the 16:10 box.
const INSET = 7; // cqh
const WIDTH = { one: 52, pair: 38 }; // cqw

const FRAME =
  "relative block overflow-hidden rounded-[var(--radius-md)] border border-[var(--hairline)]";

interface ScreenProps {
  image?: string;
  video?: string;
  poster?: string;
  alt: string;
  aspect?: string;
  // A string: next-mdx-remote blocks JS expressions, so `focus={55}` would arrive as nothing.
  focus?: string;
}

interface PlacedScreenProps extends ScreenProps {
  crop?: Crop;
  pair?: boolean;
  caption?: string;
}

interface ScreenFigureProps {
  crop: Crop;
  caption?: string;
  children: ReactNode;
}

function heightPerWidth(aspect: string, alt: string): number {
  const [w, h] = aspect.split("/").map(Number);
  if (!(w > 0 && h > 0)) {
    throw new Error(`Screen "${alt}": aspect "${aspect}" is not "w/h".`);
  }
  return h / w;
}

function validate({
  image,
  video,
  poster,
  alt,
  focus,
  crop,
}: PlacedScreenProps) {
  if (Boolean(image) === Boolean(video)) {
    throw new Error(`Screen "${alt}": set exactly one of image or video.`);
  }
  if (video && !poster)
    throw new Error(`Screen "${alt}": a video needs a poster.`);
  if (video && crop !== "whole") {
    throw new Error(
      `Screen "${alt}": a clip is always whole; use crop="whole".`,
    );
  }
  if (focus !== undefined) {
    const value = Number(focus);
    if (crop === "whole" || video) {
      throw new Error(`Screen "${alt}": focus applies to cropped stills only.`);
    }
    if (focus.trim() === "" || !(value >= 0 && value <= 100)) {
      throw new Error(`Screen "${alt}": focus must be 0–100.`);
    }
  }
}

// Placement comes from the parent through props, so Screen stays a server component.
export function Screen(props: ScreenProps) {
  const {
    image,
    video,
    poster,
    alt,
    aspect = "590/1278",
    focus,
    crop,
    pair,
    caption,
  } = props as PlacedScreenProps;
  validate(props as PlacedScreenProps);
  const ratio = heightPerWidth(aspect, alt);

  if (crop === "whole") {
    const style: CSSProperties = {
      height: `${100 - 2 * INSET}cqh`,
      aspectRatio: aspect,
    };
    return (
      <span className={`${FRAME} shrink-0`} style={style}>
        {video ? (
          <video
            src={video}
            poster={poster}
            aria-label={alt}
            controls
            muted
            playsInline
            preload="none"
            className="absolute inset-0 h-full w-full object-cover"
          />
        ) : (
          <Image
            src={image as string}
            alt={alt}
            fill
            className="object-cover"
            sizes="320px"
          />
        )}
      </span>
    );
  }

  const width = pair ? WIDTH.pair : WIDTH.one;
  const screenHeight = `${width * ratio}cqw`;
  // A focused screen starts at the top inset and moves up by `focus`% of its height, never so far that its end
  // rises above the box's bottom edge. The box's padding is outside its container, so 100cqh is the padded
  // content height: in both crops the clamp below lands the screen's end exactly on the box's edge.
  const shift =
    focus === undefined
      ? undefined
      : `translateY(calc(-1 * max(0px, min(${Number(focus) / 100} * ${screenHeight}, ${screenHeight} - 100cqh))))`;
  const wrapper: CSSProperties = {
    width: `${width}cqw`,
    alignSelf:
      crop === "top" || focus !== undefined ? "flex-start" : "flex-end",
    transform: shift,
    marginTop:
      focus !== undefined && crop === "bottom"
        ? `calc(${INSET}cqh * 100 / ${100 - INSET})`
        : undefined,
  };

  return (
    <span className="block shrink-0" style={wrapper}>
      <LightboxTrigger src={image as string} alt={alt} caption={caption}>
        <span className={FRAME} style={{ aspectRatio: aspect }}>
          <Image
            src={image as string}
            alt={alt}
            fill
            className="object-cover"
            sizes="400px"
          />
        </span>
      </LightboxTrigger>
    </span>
  );
}

export function ScreenFigure({ crop, caption, children }: ScreenFigureProps) {
  const screens = Children.toArray(children).filter(
    isValidElement,
  ) as ReactElement<PlacedScreenProps>[];
  if (screens.length < 1 || screens.length > 2) {
    throw new Error(
      `ScreenFigure: takes one or two <Screen>, got ${screens.length}.`,
    );
  }
  const pair = screens.length === 2;
  const inset = `${(INSET * 10) / 16}%`;
  const box: CSSProperties = {
    aspectRatio: "16/10",
    containerType: "size",
    // The box is its own size container, so its own padding and gap cannot use cq units: 7% of a 16:10 box
    // height is 4.375% of its width, and a flex gap's percent is of the width already.
    gap: "4%",
    paddingTop: crop === "top" ? inset : undefined,
    paddingBottom: crop === "bottom" ? inset : undefined,
  };

  return (
    <figure className="my-[var(--spacing-2xl)] w-full">
      <div
        className="flex w-full items-center justify-center overflow-hidden rounded-[var(--radius-md)] bg-[var(--surface-elevated)]"
        style={box}
      >
        {screens.map((screen) => cloneElement(screen, { crop, pair, caption }))}
      </div>
      {caption && (
        <figcaption className="body-caption mt-[var(--spacing-sm)] text-center">
          {caption}
        </figcaption>
      )}
    </figure>
  );
}
