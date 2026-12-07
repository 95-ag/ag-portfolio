import backgroundAsciiDesktopDark from "../../../../public/design-system/background-ascii-desktop-dark.png";
import backgroundAsciiDesktopLight from "../../../../public/design-system/background-ascii-desktop-light.png";
import backgroundAsciiPhoneDark from "../../../../public/design-system/background-ascii-phone-dark.png";
import backgroundAsciiPhoneLight from "../../../../public/design-system/background-ascii-phone-light.png";
import backgroundAsciiTabletDark from "../../../../public/design-system/background-ascii-tablet-dark.png";
import backgroundAsciiTabletLight from "../../../../public/design-system/background-ascii-tablet-light.png";
import { GallerySection, Specimen } from "../scaffold-kit/catalog";
import { ThemeShot } from "../scaffold-kit/theme-media";

// Captured from the live field by assets-source/design-system/capture-ascii.mjs at device-pixel ratio 3 (phone) and
// 2 (tablet, desktop); `width` is each capture's size in CSS pixels.
const TIERS = [
  {
    name: "Phone · 390px",
    light: backgroundAsciiPhoneLight,
    dark: backgroundAsciiPhoneDark,
    width: 390,
  },
  {
    name: "Tablet · 768px",
    light: backgroundAsciiTabletLight,
    dark: backgroundAsciiTabletDark,
    width: 340,
  },
  {
    name: "Desktop · 1440px",
    light: backgroundAsciiDesktopLight,
    dark: backgroundAsciiDesktopDark,
    width: 340,
  },
];

export function BackgroundSection() {
  return (
    <GallerySection
      id="background"
      title="Background"
      intro="The ambient background: a static ASCII glyph field, full-viewport and subordinate to the content. It is shown as static captures."
      mapsTo="Background"
    >
      <Specimen
        id="ascii-field"
        name="AsciiField"
        source="@/components/background/ascii-field"
        description="Glyph field: three tonal tiers (accent, ink, mute), static, no animation. Full-bleed on Home, Work, Writing, About and the error pages. The reading pages (project, post, Credits and this gallery) omit it on a phone and keep it to the outer gutters on larger tiers. Shown here as static captures of the full-bleed field at each screen tier."
        points={[
          "Each capture is the real field at its true size and opacity, taken on a full-bleed page.",
          "Below 768px in the light theme the accent tier steps down from 0.72 to 0.60.",
        ]}
      >
        <div className="flex flex-wrap items-start gap-[var(--spacing-xl)]">
          {TIERS.map((tier) => (
            <figure key={tier.name} className="m-0 max-w-full">
              <ThemeShot
                light={tier.light}
                dark={tier.dark}
                alt={`AsciiField glyph background, ${tier.name}`}
                width={tier.width}
              />
              <figcaption className="body-caption mt-[var(--spacing-sm)] text-[var(--ink-muted)]">
                {tier.name}
              </figcaption>
            </figure>
          ))}
        </div>
      </Specimen>

      <Specimen
        id="background-orchestration"
        name="BackgroundLayer"
        source="@/components/background/background-layer"
        description="The orchestration around the field; listed, not previewed."
      >
        <div className="prose-content">
          <ul>
            <li>
              BackgroundLayer: mounts the field in the app frame, fixed behind
              all page content and beneath the navigation chrome. It takes no
              pointer events; the stacked Home spotlight is an opaque surface
              and hides it.
            </li>
          </ul>
        </div>
      </Specimen>
    </GallerySection>
  );
}
