import Link from "next/link";
import { Cover } from "@/components/project/cover";
import { CoverLoop } from "@/components/project/cover-loop";
import { Tag } from "@/components/ui/display/tag";
import type { Post } from "@/lib/content/posts";
import { coverSubject, getProjectBySlug } from "@/lib/content/projects";
import { formatDate } from "@/lib/utils/format-date";
import { readingMinutes } from "@/lib/utils/reading-time";
import "@/components/writing/writing.css";

interface PostRailProps {
  post: Post;
}

// A post's facts beside its column from 1200px (DESIGN.md → Post Layout): dates, reading time, tags and the project it
// came from. Below 1200px the page shows PostFactLine instead; which one shows where belongs to the page.
export function PostRail({ post }: PostRailProps) {
  const fm = post.frontmatter;
  const project = fm.relatedProject
    ? getProjectBySlug(fm.relatedProject)
    : undefined;

  return (
    <aside className="post-rail" aria-label="About this post">
      {fm.updatedAt && (
        <div>
          <p className="insight-label">Updated</p>
          <p className="body-caption">{formatDate(fm.updatedAt)}</p>
        </div>
      )}
      <div>
        <p className="insight-label">Published</p>
        <p className="body-caption">{formatDate(fm.publishedAt)}</p>
      </div>
      <div>
        <p className="insight-label">Read</p>
        <p className="body-caption">{readingMinutes(post.body)} min</p>
      </div>
      <div>
        <p className="insight-label">Tags</p>
        <ul className="flex flex-col text-[var(--accent)]">
          {fm.tags.map((tag) => (
            <li key={tag}>
              <Tag>{tag}</Tag>
            </li>
          ))}
        </ul>
      </div>
      {project && (
        <Link
          href={`/work/${project.slug}`}
          className="post-rail-project"
          data-colour={project.frontmatter.colour}
        >
          <p className="insight-label">From the project</p>
          <CoverLoop className="post-rail-cover">
            <Cover
              subject={coverSubject(project)}
              variant="rail"
              caption={false}
            />
          </CoverLoop>
          <span className="heading-component">{project.frontmatter.title}</span>
        </Link>
      )}
    </aside>
  );
}

// The rail's facts as one line above the title, below 1200px (DESIGN.md → Post Layout). The related project is left to
// Related at the end of the post. Each fact is unbreakable and carries its separator, so the line only breaks after a
// "·" or a ",".
export function PostFactLine({ post }: PostRailProps) {
  const fm = post.frontmatter;
  const facts = [
    { text: `Published ${formatDate(fm.publishedAt)}`, tag: false },
    ...(fm.updatedAt
      ? [{ text: `Updated ${formatDate(fm.updatedAt)}`, tag: false }]
      : []),
    { text: `${readingMinutes(post.body)} min read`, tag: false },
    ...fm.tags.map((text) => ({ text, tag: true })),
  ];

  return (
    <p className="post-facts body-caption">
      {facts.map(({ text, tag }, i) => {
        const next = facts[i + 1];
        const separator = !next ? "" : tag && next.tag ? "," : " ·";
        return (
          <span key={text}>
            {tag ? (
              <span className="post-facts-tag">
                <Tag>{text}</Tag>
              </span>
            ) : (
              text
            )}
            {separator && <span aria-hidden="true">{separator}</span>}
          </span>
        );
      })}
    </p>
  );
}
