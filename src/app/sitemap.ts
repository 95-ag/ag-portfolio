import type { MetadataRoute } from "next";
import { getAllPosts } from "@/lib/content/posts";
import { getAllProjects } from "@/lib/content/projects";
import { SITE_URL } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  const projects = getAllProjects();
  const posts = getAllPosts();

  const staticRoutes: MetadataRoute.Sitemap = [
    {
      url: SITE_URL,
      changeFrequency: "monthly",
      priority: 1.0,
    },
    {
      url: `${SITE_URL}/about`,
      changeFrequency: "monthly",
      priority: 0.8,
    },
    {
      url: `${SITE_URL}/work`,
      changeFrequency: "monthly",
      priority: 0.8,
    },
    ...(posts.length > 0
      ? [
          {
            url: `${SITE_URL}/writing`,
            changeFrequency: "weekly" as const,
            priority: 0.8,
          },
        ]
      : []),
    {
      url: `${SITE_URL}/credits`,
      changeFrequency: "yearly",
      priority: 0.3,
    },
  ];

  // publishedAt is the project's own date, not the page's, so only a real updatedAt becomes a lastmod.
  const projectRoutes: MetadataRoute.Sitemap = projects.map((p) => ({
    url: `${SITE_URL}/work/${p.slug}`,
    ...(p.frontmatter.updatedAt
      ? { lastModified: new Date(p.frontmatter.updatedAt) }
      : {}),
    changeFrequency: "yearly" as const,
    priority: 0.7,
  }));

  const postRoutes: MetadataRoute.Sitemap = posts.map((p) => ({
    url: `${SITE_URL}/writing/${p.slug}`,
    lastModified: new Date(
      p.frontmatter.updatedAt ?? p.frontmatter.publishedAt,
    ),
    changeFrequency: "yearly" as const,
    priority: 0.7,
  }));

  return [...staticRoutes, ...projectRoutes, ...postRoutes];
}
