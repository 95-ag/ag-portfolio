// Generator for the project share rasters (public/projects/<slug>/cover.png) — never hand-edit the PNGs.
// The cover's complete frame, 1200×750, dark theme, in its declared
// dark mode (its slot ground when filled, surface-elevated when marker).
//
//   node assets-source/og/cover-raster.mjs <slug…> [--base http://localhost:3000] [--out tmp/hero-covers/rasters]
//                                          [--block <regex>]
//
// Writes <out>/<slug>/cover.png. Regenerate into the scratch folder, compare with the committed rasters, then copy each
// to public/projects/<slug>/cover.png.
//
// The frame is the project page's own hero cover under reduced motion, which is its complete frame (DESIGN.md → Cover
// motion), pinned to a fixed 1200×750 box. The run refuses a frame whose Caveat notes or images have not loaded, since
// a share image captured mid-load ships a fallback face or an empty box. --block aborts requests whose URL matches the
// regex; it exists to show those refusals firing.
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";
import { parse } from "yaml";

const args = process.argv.slice(2);
const option = (name, fallback) => {
  const i = args.indexOf(`--${name}`);
  if (i === -1) return fallback;
  const value = args[i + 1];
  args.splice(i, 2);
  return value;
};
const BASE = option("base", "http://localhost:3000");
const OUT = option("out", "tmp/hero-covers/rasters");
const BLOCK = option("block", null);
const slugs = args;
const FRAME = { width: 1200, height: 750 };

const fail = (slug, message) => {
  throw new Error(`cover-raster ${slug}: ${message}`);
};

// A published page or a draft; a draft renders only on a dev server, so --base must point at one.
function frontmatter(slug) {
  const found = [
    path.join("content/projects", `${slug}.mdx`),
    path.join("content/projects/_drafts", `${slug}.mdx`),
  ].filter((candidate) => fs.existsSync(candidate));
  if (found.length === 0)
    fail(slug, `no page at content/projects or its _drafts for ${slug}`);
  if (found.length > 1) fail(slug, `two pages: ${found.join(", ")}`);
  const file = found[0];
  const match = fs.readFileSync(file, "utf8").match(/^---\n([\s\S]*?)\n---/);
  if (!match) fail(slug, "no frontmatter");
  const fm = parse(match[1]);
  if (!fm.cover || !["live", "artefact"].includes(fm.cover.kind))
    fail(
      slug,
      `a raster is captured only for live or artefact covers, not ${fm.cover?.kind}`,
    );
  // A first raster comes before its heroImage: the loader refuses a heroImage whose file does not exist yet, and the
  // page must render to be captured. Only a heroImage pointing elsewhere is refused.
  const expected = `/projects/${slug}/cover.png`;
  if (fm.heroImage !== undefined && fm.heroImage !== expected)
    fail(slug, `heroImage is ${fm.heroImage}, expected ${expected}`);
  return { ...fm, expectedHeroImage: expected };
}

// Pins the hero cover to the top-left 1200×750 and hides the dev overlay; everything else stays as the page drew it.
const PIN = `
  .cover[data-variant="hero"] {
    position: fixed !important;
    inset: 0 auto auto 0 !important;
    width: ${FRAME.width}px !important;
    height: ${FRAME.height}px !important;
    aspect-ratio: auto !important;
    border-radius: 0 !important;
    z-index: 2147483647 !important;
  }
  nextjs-portal { display: none !important; }
`;

// Every refusal is returned as a message, so one run names every reason a frame is not ready.
async function frameProblems(page, darkMode) {
  return page.evaluate(
    async ({ frame, darkMode }) => {
      const problems = [];
      const cover = document.querySelector('.cover[data-variant="hero"]');
      if (!cover) return ["no hero cover on the page"];

      if (document.documentElement.dataset.theme !== "dark")
        problems.push(
          `theme is ${document.documentElement.dataset.theme}, not dark`,
        );
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
        problems.push("reduced motion is not in effect");
      if (cover.getAttribute("data-cover-dark") !== darkMode)
        problems.push(
          `frame's dark mode is ${cover.getAttribute("data-cover-dark")}, frontmatter says ${darkMode}`,
        );

      const r = cover.getBoundingClientRect();
      if (
        r.x !== 0 ||
        r.y !== 0 ||
        r.width !== frame.width ||
        r.height !== frame.height
      )
        problems.push(`frame is ${r.width}×${r.height} at ${r.x},${r.y}`);
      for (const [fx, fy] of [
        [0.02, 0.02],
        [0.98, 0.02],
        [0.5, 0.5],
        [0.02, 0.98],
        [0.98, 0.98],
      ]) {
        const hit = document.elementFromPoint(
          fx * frame.width,
          fy * frame.height,
        );
        if (!hit || !cover.contains(hit))
          problems.push(
            `something else paints over the frame at ${fx},${fy}: ${hit?.tagName}`,
          );
      }

      // The ground: the slot colour when filled, surface-elevated when marker (theme.css → Cover modes).
      const probe = document.createElement("div");
      probe.style.background =
        darkMode === "filled" ? "var(--c-cover)" : "var(--surface-elevated)";
      cover.appendChild(probe);
      const groundExpected = getComputedStyle(probe).backgroundColor;
      probe.remove();
      const ground = getComputedStyle(cover).backgroundColor;
      if (ground !== groundExpected)
        problems.push(`ground is ${ground}, expected ${groundExpected}`);

      const running = cover
        .getAnimations({ subtree: true })
        .filter((a) => a.playState === "running");
      if (running.length > 0)
        problems.push(
          `${running.length} animations still running — not a still frame`,
        );

      await document.fonts.ready;
      const handwritten = [...cover.querySelectorAll("*")].filter(
        (el) =>
          /caveat/i.test(getComputedStyle(el).fontFamily) &&
          el.textContent.trim(),
      );
      // document.fonts.check() cannot answer this: it also counts next/font's metric-matched fallback face, which is
      // never loaded. Instead every character of every note must fall in the range of a loaded Caveat subset.
      if (handwritten.length > 0) {
        const ranges = [...document.fonts]
          .filter(
            (face) => face.family === "Caveat" && face.status === "loaded",
          )
          .flatMap((face) =>
            face.unicodeRange.split(",").map((part) => {
              const [lo, hi = lo] = part.trim().replace(/^U\+/i, "").split("-");
              return [
                Number.parseInt(lo.replace(/\?/g, "0"), 16),
                Number.parseInt(hi.replace(/\?/g, "F"), 16),
              ];
            }),
          );
        if (ranges.length === 0)
          problems.push(
            `Caveat has not loaded for ${handwritten.length} notes`,
          );
        for (const el of handwritten) {
          const text = el.textContent.trim();
          const missing = [...text].filter(
            (ch) =>
              !ranges.some(
                ([lo, hi]) =>
                  ch.codePointAt(0) >= lo && ch.codePointAt(0) <= hi,
              ),
          );
          if (missing.length > 0)
            problems.push(
              `note "${text.slice(0, 30)}" has characters no loaded Caveat face covers: ${missing.join("")}`,
            );
        }
      }

      const sources = new Set();
      for (const img of cover.querySelectorAll("img")) {
        if (!img.complete || img.naturalWidth === 0)
          problems.push(`image ${img.currentSrc || img.src} has not loaded`);
      }
      for (const image of cover.querySelectorAll("image")) {
        const href =
          image.getAttribute("href") ?? image.getAttribute("xlink:href");
        if (href) sources.add(new URL(href, location.href).href);
      }
      for (const el of [cover, ...cover.querySelectorAll("*")]) {
        for (const m of getComputedStyle(el).backgroundImage.matchAll(
          /url\("?([^")]+)"?\)/g,
        ))
          sources.add(new URL(m[1], location.href).href);
      }
      for (const src of sources) {
        const img = new Image();
        img.src = src;
        try {
          await img.decode();
          if (img.naturalWidth === 0)
            problems.push(`image ${src} decoded empty`);
        } catch {
          problems.push(`image ${src} did not load`);
        }
      }
      return problems;
    },
    { frame: FRAME, darkMode },
  );
}

if (slugs.length === 0) {
  console.error(
    "usage: node assets-source/og/cover-raster.mjs <slug…> [--base <url>] [--out <dir>] [--block <regex>]",
  );
  process.exit(2);
}

const browser = await chromium.launch({ channel: "chromium" });
let failed = 0;
try {
  for (const slug of slugs) {
    try {
      const fm = frontmatter(slug);
      const context = await browser.newContext({
        viewport: { width: 1440, height: 900 },
        deviceScaleFactor: 1,
        reducedMotion: "reduce",
        colorScheme: "dark",
      });
      await context.addInitScript(
        `try { localStorage.setItem("theme", "dark"); } catch {}`,
      );
      if (BLOCK) {
        const pattern = new RegExp(BLOCK);
        await context.route(
          (url) => pattern.test(url.href),
          (route) => route.abort(),
        );
      }
      const page = await context.newPage();
      const response = await page.goto(`${BASE}/work/${slug}`, {
        waitUntil: "load",
      });
      if (!response?.ok()) fail(slug, `page answered ${response?.status()}`);
      await page.addStyleTag({ content: PIN });
      await page.evaluate(
        () =>
          new Promise((resolve) =>
            requestAnimationFrame(() => requestAnimationFrame(resolve)),
          ),
      );
      const problems = await frameProblems(page, fm.cover.dark);
      if (problems.length > 0)
        fail(slug, `refused:\n  - ${problems.join("\n  - ")}`);

      const out = path.join(OUT, slug, "cover.png");
      fs.mkdirSync(path.dirname(out), { recursive: true });
      await page
        .locator('.cover[data-variant="hero"]')
        .screenshot({ path: out, animations: "disabled" });
      console.log(`${slug}: ${out}`);
      if (fm.heroImage === undefined)
        console.log(
          `${slug}: copy it to public${fm.expectedHeroImage}, then set heroImage: "${fm.expectedHeroImage}"`,
        );
      await context.close();
    } catch (error) {
      failed++;
      console.error(error.message);
    }
  }
} finally {
  await browser.close();
}
process.exit(failed > 0 ? 1 : 0);
