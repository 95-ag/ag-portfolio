import Image, { getImageProps } from "next/image";
import {
  DiagramMotion,
  DiagramMotionLayer,
} from "@/components/mdx/diagram-motion";
import {
  type FigureWidth,
  figureWidthClass,
  WIDE_FIGURE_MEDIA,
} from "@/components/mdx/figure-width";
import { LightboxTrigger } from "@/components/ui/display/lightbox";

interface DiagramProps {
  src: string;
  alt: string;
  caption?: string;
  width?: FigureWidth;
  aspect?: string;
  /** The animated twin of `src` (DESIGN.md → Diagram); the static `src` stays the first paint and the Lightbox image. */
  motionSrc?: string;
  /** A landscape drawing of the same diagram, shown from `md` at the column's width (DESIGN.md → Diagram). */
  wideSrc?: string;
  wideAspect?: string;
}

const BOX =
  "block overflow-hidden rounded-[var(--radius-md)] border border-[var(--hairline)] bg-[var(--surface-deep)]";
const SIZES = "(max-width: 768px) 100vw, 760px";

export function Diagram({
  src,
  alt,
  caption,
  width = "default",
  aspect = "16/9",
  motionSrc,
  wideSrc,
  wideAspect,
}: DiagramProps) {
  if (Boolean(wideSrc) !== Boolean(wideAspect)) {
    throw new Error(`Diagram "${src}": wideSrc and wideAspect go together.`);
  }
  if (wideSrc && motionSrc) {
    throw new Error(
      `Diagram "${src}": a diagram with a wide drawing has no animated twin.`,
    );
  }

  const box = wideSrc ? (
    <ArtDirectedBox
      src={src}
      wideSrc={wideSrc}
      alt={alt}
      aspect={aspect}
      wideAspect={wideAspect as string}
      caption={caption}
    />
  ) : (
    <LightboxTrigger src={src} alt={alt} caption={caption}>
      <span className={BOX}>
        <span style={{ aspectRatio: aspect }} className="relative block w-full">
          <Image
            src={src}
            alt={alt}
            fill
            className="object-contain"
            sizes={SIZES}
          />
          {motionSrc && <DiagramMotionLayer />}
        </span>
      </span>
    </LightboxTrigger>
  );

  return (
    <figure
      className={`my-[var(--spacing-2xl)] mx-auto ${figureWidthClass[width]} ${wideSrc ? "md:max-w-none" : ""}`}
    >
      {motionSrc ? (
        <DiagramMotion motionSrc={motionSrc}>{box}</DiagramMotion>
      ) : (
        box
      )}
      {caption && (
        <figcaption className="body-caption mt-[var(--spacing-sm)] text-center">
          {caption}
        </figcaption>
      )}
    </figure>
  );
}

// Art direction: one <picture>, so a browser fetches only the drawing its width selects. The box's aspect switches
// at the same width, and the Lightbox opens the same drawing.
function ArtDirectedBox({
  src,
  wideSrc,
  alt,
  aspect,
  wideAspect,
  caption,
}: {
  src: string;
  wideSrc: string;
  alt: string;
  aspect: string;
  wideAspect: string;
  caption?: string;
}) {
  const common = { alt, fill: true, sizes: SIZES };
  const { props: wide } = getImageProps({ ...common, src: wideSrc });
  const { props: narrow } = getImageProps({ ...common, src });
  const aspects = {
    "--diagram-aspect": aspect,
    "--diagram-aspect-wide": wideAspect,
  } as React.CSSProperties;

  return (
    <LightboxTrigger
      src={src}
      wide={{ src: wideSrc, media: WIDE_FIGURE_MEDIA }}
      alt={alt}
      caption={caption}
    >
      <span className={BOX}>
        <span
          style={aspects}
          className="relative block aspect-[var(--diagram-aspect)] w-full md:aspect-[var(--diagram-aspect-wide)]"
        >
          <picture>
            <source
              media={WIDE_FIGURE_MEDIA}
              srcSet={wide.srcSet ?? wide.src}
            />
            <img {...narrow} alt={alt} className="object-contain" />
          </picture>
        </span>
      </span>
    </LightboxTrigger>
  );
}
