// Generator for the site-wide share card (public/og-card.png) — never hand-edit the PNG.
// Spec: the owner's OG card design (white card, glyph field, name + offer, Components Radar laptop + wedding-site phone).
//
//   next build && next start -p 3100            # the card is rendered inside the production build's /about
//   node assets-source/og/og-card.mjs [--base http://localhost:3100] [--out tmp/og-card] [--safe 120]
//                                     [--laptop-url <url>] [--phone-url <url>]
//
// Writes og-card.png (1200×630) and og-card-safe-zone.png (the same frame with the safe area drawn) to --out.
// Regenerate into the scratch folder, have the owner approve the PNG it produced, then copy it to public/og-card.png.
//
// The card is drawn on the site's own /about page, so fonts, colour tokens and glyph tier classes are the site's.
// The glyph field's constants are read from ascii-field.tsx; its PRNG and loop are copied (a .mjs cannot import the
// .tsx) and pinned by a parity check against the live /about field before anything is drawn.
// The two sites are captured live on every run, with no fallback: a blank capture, a not-found page, a dialog,
// a large fixed layer or a bar along the bottom edge (a consent banner) fails the run.
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";

const arg = (name, fallback) => {
  const i = process.argv.indexOf(`--${name}`);
  return i > -1 ? process.argv[i + 1] : fallback;
};
const BASE = arg("base", "http://localhost:3100");
const OUT = arg("out", "tmp/og-card");
const SAFE = Number(arg("safe", "120"));
const LAPTOP_URL = arg(
  "laptop-url",
  "https://components101.com/components-radar/",
);
const PHONE_URL = arg("phone-url", "https://red-thread-wedding.vercel.app");

const CARD = { width: 1200, height: 630 };
const TEXT_BOTTOM = 480; // X's phone app lays its domain pill over the bottom 150px.
// Enlarged for feed size (site: 30 / 13). The card's grid is one cell past each edge (pad 1), where the site
// uses two; the parity check reads the site's own pad, so the two are independent.
const FIELD = { cell: 48, glyphPx: 21, pad: 1 };
const NAME = "Aishwarya Ganesan";
const OFFER = [
  "Freelance partner for AI systems,",
  "web design and development",
];
const NAME_OFFER_GAP = 30;
const TEXT_DEVICE_GAP = 56;
const GROUP = { width: 476, height: 307 };

const fail = (message) => {
  throw new Error(`og-card: ${message}`);
};

function readFieldConstants(source) {
  const one = (label, re) => {
    const all = [...source.matchAll(new RegExp(re.source, "g"))];
    if (all.length !== 1)
      fail(
        `ascii-field.tsx: expected one match for ${label}, found ${all.length}`,
      );
    return all[0][1];
  };
  const glyphs = [
    ...one("GLYPHS", /const GLYPHS = \[([\s\S]*?)\];/).matchAll(/"([^"]*)"/g),
  ].map((m) => m[1]);
  if (glyphs.length === 0) fail("ascii-field.tsx: GLYPHS parsed empty");
  const jitters = [
    ...source.matchAll(/\(rand\(\) - 0\.5\) \* CELL \* ([\d.]+)/g),
  ].map((m) => Number(m[1]));
  if (jitters.length !== 2 || jitters[0] !== jitters[1])
    fail(
      `ascii-field.tsx: expected two equal jitter factors, found ${jitters}`,
    );
  return {
    seed: Number(one("SEED", /const SEED = (\d+);/)),
    glyphs,
    cell: Number(one("CELL", /const CELL = (\d+);/)),
    density: Number(one("DENSITY", /const DENSITY = ([\d.]+);/)),
    opacity: Number(
      one("FULL_BLEED_OPACITY", /const FULL_BLEED_OPACITY = ([\d.]+);/),
    ),
    pad: Number(one("column pad", /Math\.ceil\(W \/ CELL\) \+ (\d+)/)),
    jitter: jitters[0],
    accentBelow: Number(one("accent tier", /(?<!else )if \(tier < ([\d.]+)\)/)),
    inkBelow: Number(one("ink tier", /else if \(tier < ([\d.]+)\)/)),
  };
}

function mulberry32(seed) {
  return () => {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// The site's loop, rand() calls in the same order: keep, glyph, left, top, tier.
function fieldGlyphs({ width, height, cell, pad, c }) {
  const cols = Math.ceil(width / cell) + pad;
  const rows = Math.ceil(height / cell) + pad;
  const rand = mulberry32(c.seed);
  const out = [];
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      if (rand() > c.density) continue;
      const char = c.glyphs[Math.floor(rand() * c.glyphs.length)];
      const left = `${x * cell + (rand() - 0.5) * cell * c.jitter}px`;
      const top = `${y * cell + (rand() - 0.5) * cell * c.jitter}px`;
      const t = rand();
      const tier =
        t < c.accentBelow ? "accent" : t < c.inkBelow ? "ink" : "mute";
      out.push({ char, left, top, tier });
    }
  }
  return out;
}

async function openSitePage(browser, viewport) {
  const context = await browser.newContext({
    viewport,
    deviceScaleFactor: 1,
    colorScheme: "light",
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  const response = await page.goto(`${BASE}/about`, { waitUntil: "load" });
  if (!response?.ok()) fail(`${BASE}/about answered ${response?.status()}`);
  await page.evaluate(() => document.fonts.ready);
  return { context, page };
}

async function assertParity(browser, c) {
  const { context, page } = await openSitePage(browser, {
    width: 1440,
    height: 900,
  });
  await page.waitForTimeout(400);
  const live = await page.evaluate(() => ({
    width: window.innerWidth,
    height: Math.max(window.innerHeight, document.documentElement.scrollHeight),
    spans: [...document.querySelectorAll('span[class^="ascii-bg-glyph-"]')].map(
      (s) => ({
        char: s.textContent,
        left: s.style.left,
        top: s.style.top,
        tier: s.className.replace("ascii-bg-glyph-", ""),
      }),
    ),
  }));
  await context.close();
  const mine = fieldGlyphs({
    width: live.width,
    height: live.height,
    cell: c.cell,
    pad: c.pad,
    c,
  });
  if (live.spans.length === 0)
    fail("parity: the live /about field has no glyphs");
  if (mine.length !== live.spans.length)
    fail(`parity: ${mine.length} glyphs computed, ${live.spans.length} live`);
  // The browser keeps an inline length to 6 significant digits, so positions compare to 0.01px —
  // far below the whole-pixel moves a changed constant makes.
  const near = (a, b) =>
    Math.abs(Number.parseFloat(a) - Number.parseFloat(b)) < 0.01;
  const i = mine.findIndex((g, k) => {
    const l = live.spans[k];
    return (
      g.char !== l.char ||
      g.tier !== l.tier ||
      !near(g.left, l.left) ||
      !near(g.top, l.top)
    );
  });
  if (i > -1)
    fail(
      `parity: glyph ${i} differs — computed ${JSON.stringify(mine[i])}, live ${JSON.stringify(live.spans[i])}`,
    );
  console.log(`parity: ${mine.length} glyphs match the live /about field`);
}

async function captureSite(
  browser,
  { url, contextOptions, hideFooters, name },
) {
  const context = await browser.newContext({
    ...contextOptions,
    colorScheme: "light",
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  const response = await page.goto(url, {
    waitUntil: "networkidle",
    timeout: 90000,
  });
  if (response && !response.ok())
    fail(`${name}: ${url} answered ${response.status()}`);
  await page.evaluate(() => document.fonts.ready);
  if (hideFooters)
    await page.addStyleTag({ content: "footer { display: none !important; }" });
  await page.waitForTimeout(1500);
  const overlay = await page.evaluate(() => {
    const area = innerWidth * innerHeight;
    const visible = (el) => {
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      return (
        r.width > 0 &&
        r.height > 0 &&
        cs.visibility !== "hidden" &&
        cs.display !== "none" &&
        Number(cs.opacity) > 0
      );
    };
    const dialogs = [
      ...document.querySelectorAll(
        '[role="dialog"], [aria-modal="true"], dialog[open]',
      ),
    ].filter(visible);
    if (dialogs.length) return `dialog: ${dialogs[0].outerHTML.slice(0, 120)}`;
    const heading = [
      document.title,
      ...[...document.querySelectorAll("h1, h2")].map((h) => h.textContent),
    ].join(" | ");
    if (/\b404\b|not found/i.test(heading))
      return `not-found page: ${heading.slice(0, 120)}`;
    for (const el of document.querySelectorAll("body *")) {
      const pos = getComputedStyle(el).position;
      if (pos !== "fixed" && pos !== "sticky") continue;
      if (!visible(el)) continue;
      const r = el.getBoundingClientRect();
      const w = Math.max(
        0,
        Math.min(r.right, innerWidth) - Math.max(r.left, 0),
      );
      const h = Math.max(
        0,
        Math.min(r.bottom, innerHeight) - Math.max(r.top, 0),
      );
      if (w * h >= 0.2 * area)
        return `${pos} element covers ${Math.round((100 * w * h) / area)}%: ${el.outerHTML.slice(0, 120)}`;
      // A consent bar is short but spans the width along the bottom; a sticky header sits at the top.
      if (
        w >= 0.8 * innerWidth &&
        r.bottom >= innerHeight - 2 &&
        r.top > innerHeight / 2
      )
        return `${pos} bar along the bottom edge: ${el.outerHTML.slice(0, 120)}`;
    }
    return null;
  });
  if (overlay) fail(`${name}: overlay on ${url} — ${overlay}`);
  const png = await page.screenshot();
  await context.close();
  return png;
}

async function assertNotBlank(page, png, name) {
  const distinct = await page.evaluate(
    async (src) => {
      const img = new Image();
      img.src = src;
      await img.decode();
      const canvas = document.createElement("canvas");
      canvas.width = 64;
      canvas.height = 64;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(img, 0, 0, 64, 64);
      const d = ctx.getImageData(0, 0, 64, 64).data;
      const colours = new Set();
      for (let i = 0; i < d.length; i += 4)
        colours.add(
          ((d[i] >> 4) << 8) | ((d[i + 1] >> 4) << 4) | (d[i + 2] >> 4),
        );
      return colours.size;
    },
    `data:image/png;base64,${png.toString("base64")}`,
  );
  if (distinct <= 16)
    fail(`${name}: capture looks blank (${distinct} distinct colours)`);
  console.log(`${name}: ${distinct} distinct colours`);
}

const CARD_CSS = `
  body > *:not(#og-card) { display: none !important; }
  #og-card { position: fixed; left: 0; top: 0; width: ${CARD.width}px; height: ${CARD.height}px; overflow: hidden;
    background: var(--surface); z-index: 2147483647; }
  #og-card .field { position: absolute; inset: 0; font-size: ${FIELD.glyphPx}px; }
  #og-card .field span { position: absolute; user-select: none; }
  #og-card .txt { position: absolute; display: flex; flex-direction: column; gap: ${NAME_OFFER_GAP}px; }
  #og-card .name { font-family: var(--font-manrope); font-weight: 600; letter-spacing: -0.025em; line-height: 1.1;
    color: var(--ink); white-space: nowrap; width: max-content; }
  #og-card .offer { font-family: var(--font-inter); font-weight: 400; font-size: 32px; line-height: 1.4167;
    color: var(--ink-lead); white-space: nowrap; }
  #og-card .offer span { display: block; width: max-content; }
  #og-card .grp { position: absolute; width: ${GROUP.width}px; height: ${GROUP.height}px; transform-origin: 0 0; }
  #og-card .abs { position: absolute; }
  #og-card .scr { background: #111; border-radius: 14px 14px 0 0; padding: 9px 9px 11px; border: 1px solid #2b2b2b; }
  #og-card .scr img { display: block; width: 100%; aspect-ratio: 16 / 10; object-fit: cover; object-position: top; border-radius: 3px; }
  #og-card .base { height: 15px; background: #c9c9c9; border-radius: 0 0 14px 14px; margin: 0 -34px; border-bottom: 3px solid #a9a9a9; }
  #og-card .phone { background: #111; border-radius: 32px; padding: 8px; border: 1px solid #2b2b2b; }
  #og-card .phone img { display: block; width: 100%; aspect-ratio: 390 / 844; object-fit: cover; object-position: top; border-radius: 25px; }
  #og-card .ov { display: none; position: absolute; inset: 0; }
  #og-card.show-ov .ov { display: block; }
`;

async function renderCard(page, { laptop, phone, glyphs, c }) {
  await page.addStyleTag({ content: CARD_CSS });
  return page.evaluate(
    async ({
      laptop,
      phone,
      glyphs,
      opacity,
      NAME,
      OFFER,
      SAFE,
      TEXT_BOTTOM,
      TEXT_DEVICE_GAP,
      GROUP,
      CARD,
    }) => {
      const el = (tag, cls, parent) => {
        const e = document.createElement(tag);
        if (cls) e.className = cls;
        parent?.appendChild(e);
        return e;
      };
      const card = el("div", "", document.body);
      card.id = "og-card";

      const field = el("div", "field font-mono leading-none", card);
      field.style.opacity = String(opacity);
      for (const g of glyphs) {
        const s = el("span", `ascii-bg-glyph-${g.tier}`, field);
        s.textContent = g.char;
        s.style.left = g.left;
        s.style.top = g.top;
      }

      const txt = el("div", "txt", card);
      const name = el("div", "name", txt);
      name.textContent = NAME;
      const offer = el("div", "offer", txt);
      const lines = OFFER.map((line) => {
        const s = el("span", "", offer);
        s.textContent = line;
        return s;
      });

      // Sized by measurement, not a fixed 56.5px, so a font rendering difference cannot make the name overflow.
      name.style.fontSize = "100px";
      const longer = Math.max(
        ...lines.map((l) => l.getBoundingClientRect().width),
      );
      name.style.fontSize = `${(100 * longer) / name.getBoundingClientRect().width}px`;

      const tw = txt.getBoundingClientRect().width;
      const th = txt.getBoundingClientRect().height;
      txt.style.left = `${SAFE}px`;
      txt.style.top = `${SAFE + (TEXT_BOTTOM - SAFE - th) / 2}px`;

      const grp = el("div", "grp", card);
      grp.innerHTML = `<div class="abs laptop" style="left:34px;top:0;width:380px"><div class="scr"><img alt=""></div><div class="base"></div></div>
        <div class="abs phone" style="left:344px;top:40px;width:132px"><img alt=""></div>`;
      const [lapImg, phoneImg] = grp.querySelectorAll("img");
      lapImg.src = laptop;
      phoneImg.src = phone;
      await Promise.all([lapImg.decode(), phoneImg.decode()]);
      const availW = CARD.width - SAFE - (SAFE + tw + TEXT_DEVICE_GAP);
      const availH = CARD.height - 2 * SAFE;
      const scale = Math.min(1, availW / GROUP.width, availH / GROUP.height);
      grp.style.transform = `scale(${scale})`;
      grp.style.left = `${CARD.width - SAFE - GROUP.width * scale}px`;
      grp.style.top = `${SAFE + (availH - GROUP.height * scale) / 2}px`;

      const ov = el("div", "ov", card);
      ov.innerHTML = `<div style="position:absolute;left:${SAFE}px;top:${SAFE}px;right:${SAFE}px;bottom:${SAFE}px;border:3px dashed #2a7de1"></div>
        <div style="position:absolute;left:0;right:0;top:${TEXT_BOTTOM}px;bottom:0;background:rgba(225,42,42,.14);border-top:2px solid #e12a2a"></div>
        <div style="position:absolute;left:${SAFE}px;top:${SAFE - 26}px;font:600 18px system-ui;color:#2a7de1">safe area ${SAFE}px · text above y = ${TEXT_BOTTOM}</div>`;

      return { nameSize: name.style.fontSize, scale: Number(scale.toFixed(3)) };
    },
    {
      laptop,
      phone,
      glyphs,
      opacity: c.opacity,
      NAME,
      OFFER,
      SAFE,
      TEXT_BOTTOM,
      TEXT_DEVICE_GAP,
      GROUP,
      CARD,
    },
  );
}

async function assertCard(page, { safe }) {
  const boxes = await page.evaluate(() => {
    const rect = (e) => {
      const r = e.getBoundingClientRect();
      return {
        left: r.left,
        top: r.top,
        right: r.right,
        bottom: r.bottom,
        width: r.width,
      };
    };
    const lineTops = (e) => {
      const range = document.createRange();
      range.selectNodeContents(e);
      return new Set([...range.getClientRects()].map((r) => Math.round(r.top)))
        .size;
    };
    const card = document.getElementById("og-card");
    const name = card.querySelector(".name");
    const lines = [...card.querySelectorAll(".offer span")];
    return {
      name: rect(name),
      nameLines: lineTops(name),
      offerLines: lines.map(lineTops).reduce((a, b) => a + b, 0),
      offer: lines.map(rect),
      txt: rect(card.querySelector(".txt")),
      screen: rect(card.querySelector(".scr")),
      base: rect(card.querySelector(".base")),
      phone: rect(card.querySelector(".phone")),
    };
  });
  const problems = [];
  const inside = (label, b) => {
    if (
      b.left < safe ||
      b.top < safe ||
      b.right > CARD.width - safe ||
      b.bottom > CARD.height - safe
    )
      problems.push(
        `${label} [${[b.left, b.top, b.right, b.bottom].map((v) => v.toFixed(1))}] crosses the ${safe}px safe area`,
      );
  };
  inside("name", boxes.name);
  for (const [i, b] of boxes.offer.entries()) inside(`offer line ${i + 1}`, b);
  inside("laptop screen", boxes.screen);
  inside("laptop base", boxes.base);
  inside("phone", boxes.phone);
  if (boxes.txt.bottom > TEXT_BOTTOM)
    problems.push(
      `text bottom ${boxes.txt.bottom.toFixed(1)} is below y = ${TEXT_BOTTOM}`,
    );
  if (boxes.nameLines !== 1)
    problems.push(`name wraps to ${boxes.nameLines} lines`);
  if (boxes.offerLines !== 2)
    problems.push(`offer sets ${boxes.offerLines} lines, not 2`);
  const longer = Math.max(...boxes.offer.map((b) => b.width));
  if (Math.abs(boxes.name.width - longer) > 1)
    problems.push(
      `name ${boxes.name.width.toFixed(1)}px vs offer ${longer.toFixed(1)}px`,
    );
  if (problems.length) fail(`card checks:\n  ${problems.join("\n  ")}`);
  return boxes;
}

async function assertFonts(page) {
  const missing = await page.evaluate(async () => {
    const family = (v) =>
      getComputedStyle(document.documentElement)
        .getPropertyValue(v)
        .split(",")[0]
        .trim();
    const want = [
      ["600", family("--font-manrope")],
      ["400", family("--font-inter")],
    ];
    const out = [];
    for (const [weight, fam] of want) {
      await document.fonts.load(`${weight} 32px ${fam}`);
      if (!document.fonts.check(`${weight} 32px ${fam}`))
        out.push(`${weight} ${fam}`);
      const face = [...document.fonts].find(
        (f) =>
          fam.replace(/['"]/g, "") === f.family.replace(/['"]/g, "") &&
          f.status === "loaded",
      );
      if (!face) out.push(`${fam} (no loaded face)`);
    }
    return out;
  });
  if (missing.length) fail(`fonts not loaded: ${missing.join(", ")}`);
}

async function main() {
  const source = fs.readFileSync(
    path.join("src", "components", "background", "ascii-field.tsx"),
    "utf8",
  );
  const c = readFieldConstants(source);
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ channel: "chromium" });
  try {
    await assertParity(browser, c);

    const laptop = await captureSite(browser, {
      name: "laptop",
      url: LAPTOP_URL,
      contextOptions: {
        viewport: { width: 1024, height: 640 },
        deviceScaleFactor: 2,
      },
      hideFooters: true,
    });
    const phone = await captureSite(browser, {
      name: "phone",
      url: PHONE_URL,
      contextOptions: {
        viewport: { width: 390, height: 844 },
        deviceScaleFactor: 2,
        isMobile: true,
        hasTouch: true,
      },
      hideFooters: false,
    });

    const { context, page } = await openSitePage(browser, CARD);
    await assertNotBlank(page, laptop, "laptop");
    await assertNotBlank(page, phone, "phone");
    fs.writeFileSync(path.join(OUT, "laptop.png"), laptop);
    fs.writeFileSync(path.join(OUT, "phone.png"), phone);

    const glyphs = fieldGlyphs({
      ...CARD,
      cell: FIELD.cell,
      pad: FIELD.pad,
      c,
    });
    const layout = await renderCard(page, {
      laptop: `data:image/png;base64,${laptop.toString("base64")}`,
      phone: `data:image/png;base64,${phone.toString("base64")}`,
      glyphs,
      c,
    });
    await assertFonts(page);
    await page.waitForTimeout(300);
    const boxes = await assertCard(page, { safe: SAFE });

    const clip = { x: 0, y: 0, ...CARD };
    await page.screenshot({ path: path.join(OUT, "og-card.png"), clip });
    await page.evaluate(() =>
      document.getElementById("og-card").classList.add("show-ov"),
    );
    await page.screenshot({
      path: path.join(OUT, "og-card-safe-zone.png"),
      clip,
    });
    await context.close();

    const r = (b) => [b.left, b.top, b.right, b.bottom].map(Math.round);
    console.log(
      JSON.stringify({
        ...layout,
        glyphs: glyphs.length,
        text: r(boxes.txt),
        screen: r(boxes.screen),
        base: r(boxes.base),
        phone: r(boxes.phone),
      }),
    );
    console.log(
      `wrote ${path.join(OUT, "og-card.png")} and og-card-safe-zone.png`,
    );
  } finally {
    await browser.close();
  }
}

await main();
