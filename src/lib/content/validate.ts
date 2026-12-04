import fs from "node:fs";
import path from "node:path";

const KEBAB_CASE = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const PUBLIC_DIR = path.join(process.cwd(), "public");

// The slug is the filename, and it reaches URLs and the RSS feed unescaped.
export function assertKebabSlug(slug: string, filename: string): void {
  if (!KEBAB_CASE.test(slug)) {
    throw new Error(`${filename}: the filename must be lowercase kebab-case.`);
  }
}

const MAX_FEATURED = 5;

interface ProjectSetEntry {
  slug: string;
  frontmatter: { colour: number; featured: boolean };
}

// Rules over the whole project set: the spotlight's cap.
export function assertProjectSet(projects: ProjectSetEntry[]): void {
  const featured = projects.filter((p) => p.frontmatter.featured);
  if (featured.length > MAX_FEATURED) {
    throw new Error(
      `Too many featured projects (${featured.length}). Maximum is ${MAX_FEATURED}.`,
    );
  }
}

// The loader re-reads the set on every call, so each shared slot is reported once per process.
const reportedSharedSlots = new Set<string>();

// Twelve slots cannot stay unique past twelve projects, so a shared slot warns rather than fails. Pass published
// projects only: a draft must never hold a slot against a published one.
export function warnSharedColours(projects: ProjectSetEntry[]): void {
  const slotOwner = new Map<number, string>();
  for (const { slug, frontmatter } of projects) {
    const owner = slotOwner.get(frontmatter.colour);
    if (owner === undefined) {
      slotOwner.set(frontmatter.colour, slug);
      continue;
    }
    const message = `Projects "${owner}" and "${slug}" share colour ${frontmatter.colour}; pick an unused slot while one is free.`;
    if (!reportedSharedSlots.has(message)) {
      reportedSharedSlots.add(message);
      console.warn(message);
    }
  }
}

export function assertPublicFiles(
  filename: string,
  paths: Record<string, string | undefined>,
): void {
  for (const [field, webPath] of Object.entries(paths)) {
    if (webPath && !fs.existsSync(path.join(PUBLIC_DIR, webPath))) {
      throw new Error(
        `Invalid frontmatter in ${filename}:\n  [${field}] no file at public${webPath}`,
      );
    }
  }
}

// Presentation in content goes through named props (DESIGN.md → Components → Document). Code samples
// may legitimately show `className=`, so fenced blocks and inline code are skipped.
export function assertNoClassName(body: string, filename: string): void {
  let inFence = false;
  const lines: number[] = [];
  body.split("\n").forEach((line, i) => {
    if (/^\s*(```|~~~)/.test(line)) {
      inFence = !inFence;
      return;
    }
    if (!inFence && /\bclassName=/.test(line.replace(/`[^`]*`/g, ""))) {
      lines.push(i + 1);
    }
  });
  if (lines.length > 0) {
    throw new Error(
      `${filename}: className is not allowed in MDX content (body lines ${lines.join(", ")}); use the component's named props.`,
    );
  }
}
