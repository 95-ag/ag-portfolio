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
import { ScreenClip } from "./screen-clip";
import geometry from "./screen-figure-geometry.json";

const CROPS = ["whole", "top", "bottom"] as const;
type Crop = (typeof CROPS)[number];

// Geometry from DESIGN.md → ScreenFigure, shared with the clip generator (assets-source/screen-clips/bake.py).
// Inset is a % of the box's height, widths a % of its width (cqw).
const { box: BOX, inset: INSET, width: WIDTH } = geometry;

const FRAME =
  "relative block overflow-hidden rounded-[var(--radius-md)] border border-[var(--hairline)]";

interface ScreenProps {
  image?: string;
  // A clip is baked to the whole box once per theme: video / poster are the light render.
  video?: string;
  poster?: string;
  videoDark?: string;
  posterDark?: string;
  // An upright recording alone, one render for both themes: the Lightbox opens it on an upright window.
  screenVideo?: string;
  screenPoster?: string;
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
  crop?: Crop;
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

function validateClip({
  video,
  poster,
  videoDark,
  posterDark,
  screenVideo,
  screenPoster,
  alt,
  aspect,
  focus,
}: ScreenProps) {
  if (!(poster && videoDark && posterDark)) {
    throw new Error(
      `Screen "${alt}": a clip needs video, poster, videoDark and posterDark.`,
    );
  }
  if (video === videoDark || poster === posterDark) {
    throw new Error(
      `Screen "${alt}": a clip's light and dark renders must be different files.`,
    );
  }
  if (Boolean(screenVideo) !== Boolean(screenPoster)) {
    throw new Error(
      `Screen "${alt}": screenVideo and screenPoster go together.`,
    );
  }
  if (aspect !== undefined || focus !== undefined) {
    throw new Error(
      `Screen "${alt}": a clip fills the box; aspect and focus are baked in.`,
    );
  }
}

function validateStill({
  poster,
  videoDark,
  posterDark,
  screenVideo,
  screenPoster,
  alt,
  aspect,
  focus,
  crop,
}: PlacedScreenProps) {
  if (poster || videoDark || posterDark || screenVideo || screenPoster) {
    throw new Error(
      `Screen "${alt}": poster, videoDark, posterDark, screenVideo and screenPoster belong to a clip.`,
    );
  }
  if (aspect === undefined) {
    throw new Error(`Screen "${alt}": a still needs its aspect, "w/h".`);
  }
  if (focus !== undefined) {
    const value = Number(focus);
    if (crop === "whole") {
      throw new Error(`Screen "${alt}": focus applies to cropped stills only.`);
    }
    if (focus.trim() === "" || !(value >= 0 && value <= 100)) {
      throw new Error(`Screen "${alt}": focus must be 0–100.`);
    }
  }
}

// Placement comes from the parent through props, so Screen stays a server component.
export function Screen(props: ScreenProps) {
  const { image, video, alt, aspect, focus, crop, pair, caption } =
    props as PlacedScreenProps;
  // ScreenFigure always passes `pair`, so its absence means a Screen placed directly in MDX, outside any box.
  if (pair === undefined) {
    throw new Error(`Screen "${alt}": use Screen inside a ScreenFigure.`);
  }
  if (Boolean(image) === Boolean(video)) {
    throw new Error(`Screen "${alt}": set exactly one of image or video.`);
  }
  if (video) {
    validateClip(props);
    const { poster, videoDark, posterDark, screenVideo, screenPoster } = props;
    return (
      <ScreenClip
        video={video}
        poster={poster as string}
        videoDark={videoDark as string}
        posterDark={posterDark as string}
        screen={
          screenVideo && screenPoster
            ? { video: screenVideo, poster: screenPoster }
            : undefined
        }
        alt={alt}
        caption={caption}
      />
    );
  }
  validateStill(props as PlacedScreenProps);
  const ratio = heightPerWidth(aspect as string, alt);

  if (crop === "whole") {
    const style: CSSProperties = {
      height: `${100 - 2 * INSET}cqh`,
      aspectRatio: aspect,
    };
    return (
      <span className={`${FRAME} shrink-0`} style={style}>
        <Image
          src={image as string}
          alt={alt}
          fill
          className="object-cover"
          sizes="320px"
        />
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
  const clip = screens.some((screen) => screen.props.video);
  if (clip && (screens.length > 1 || crop !== undefined)) {
    throw new Error(
      "ScreenFigure: a clip is alone in its box and takes no crop; its crop is baked in.",
    );
  }
  if (crop !== undefined && !CROPS.includes(crop)) {
    throw new Error(
      `ScreenFigure: crop "${crop}" is not one of ${CROPS.join(" | ")}.`,
    );
  }
  if (!clip && crop === undefined) {
    throw new Error("ScreenFigure: stills need a crop, whole | top | bottom.");
  }
  const pair = screens.length === 2;
  const [boxW, boxH] = BOX.split("/").map(Number);
  const inset = `${(INSET * boxH) / boxW}%`;
  const box: CSSProperties = clip
    ? { aspectRatio: BOX }
    : {
        aspectRatio: BOX,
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
        className="relative flex w-full items-center justify-center overflow-hidden rounded-[var(--radius-md)] bg-[var(--surface-elevated)]"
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
