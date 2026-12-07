import type { MetadataRoute } from "next";
import { getAllPosts, getLatestPostDate, getTags, getTopics, isIndexable } from "@/lib/blog";

export const dynamic = "force-static";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://www.amrz9.com";

// Bump this when the static pages' content meaningfully changes.
const PAGES_UPDATED = "2026-12-07";

function latest(...dates: (string | undefined)[]): Date {
  const newest = dates.filter(Boolean).sort().at(-1) || PAGES_UPDATED;
  return new Date(`${newest}T00:00:00Z`);
}

export default function sitemap(): MetadataRoute.Sitemap {
  const posts = getAllPosts();
  const latestPost = getLatestPostDate();
  const pagesUpdated = latest(PAGES_UPDATED);

  const page = (
    path: string,
    changeFrequency: MetadataRoute.Sitemap[number]["changeFrequency"],
    priority: number,
    lastModified: Date = pagesUpdated
  ) => ({ url: `${SITE_URL}${path}`, lastModified, changeFrequency, priority });

  const staticRoutes: MetadataRoute.Sitemap = [
    page("/", "weekly", 1),
    page("/about", "monthly", 0.9),
    page("/projects", "monthly", 0.9),
    // The blog index changes whenever a post ships.
    page("/blog", "weekly", 0.9, latest(PAGES_UPDATED, latestPost)),
    page("/experience", "monthly", 0.8),
    page("/education", "monthly", 0.8),
    page("/cv", "monthly", 0.8),
    page("/privacy", "yearly", 0.3),
  ];

  const postRoutes: MetadataRoute.Sitemap = posts.map((post) => ({
    url: `${SITE_URL}/blog/${post.slug}`,
    lastModified: new Date(`${post.updatedAt || post.date}T00:00:00Z`),
    changeFrequency: "monthly",
    priority: 0.8,
  }));

  // Topic and tag archives join the sitemap once they have enough posts to be useful.
  const archiveRoutes: MetadataRoute.Sitemap = [
    ...getTopics().filter(isIndexable).map((g) => ({ g, kind: "topic" })),
    ...getTags().filter(isIndexable).map((g) => ({ g, kind: "tag" })),
  ].map(({ g, kind }) => ({
    url: `${SITE_URL}/blog/${kind}/${g.slug}`,
    lastModified: latest(...g.posts.map((p) => p.updatedAt || p.date)),
    changeFrequency: "weekly" as const,
    priority: kind === "topic" ? 0.6 : 0.5,
  }));

  return [...staticRoutes, ...postRoutes, ...archiveRoutes];
}
