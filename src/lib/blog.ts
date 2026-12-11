import fs from "fs";
import path from "path";
import {
  MIN_POSTS_TO_INDEX,
  formatPostDate,
  parsePostFile,
  taxonomySlug,
  type BlogPost,
  type BlogPostMeta,
} from "./blog-render";

export * from "./blog-render";

const BLOG_DIR = path.join(process.cwd(), "content", "blog");

function readPostFile(filePath: string, slug: string): BlogPost {
  return parsePostFile(fs.readFileSync(filePath, "utf8"), slug);
}

export function getAllPosts(): BlogPostMeta[] {
  if (!fs.existsSync(BLOG_DIR)) return [];

  const files = fs
    .readdirSync(BLOG_DIR)
    .filter((file) => file.endsWith(".md") || file.endsWith(".mdx"));

  const posts: BlogPostMeta[] = [];
  for (const file of files) {
    const slug = file.replace(/\.(md|mdx)$/, "");
    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    const { content, ...meta } = readPostFile(path.join(BLOG_DIR, file), slug);
    if (!meta.published) continue;
    posts.push(meta);
  }

  return posts.sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : a.slug.localeCompare(b.slug)));
}

export function getPostBySlug(slug: string): BlogPost | null {
  if (!fs.existsSync(BLOG_DIR)) return null;

  const candidates = [
    path.join(BLOG_DIR, `${slug}.md`),
    path.join(BLOG_DIR, `${slug}.mdx`),
  ];

  const filePath = candidates.find((p) => fs.existsSync(p));
  if (!filePath) return null;
  return readPostFile(filePath, slug);
}

export function getRelatedPosts(
  currentSlug: string,
  tags: string[],
  limit = 3,
  cluster?: string,
): BlogPostMeta[] {
  // Same topic counts most, then shared tags; newer posts win ties.
  const wanted = new Set(tags.map((t) => t.toLowerCase()));
  const scored = getAllPosts()
    .filter((p) => p.slug !== currentSlug)
    .map((post) => ({
      post,
      score:
        (cluster && post.cluster === cluster ? 3 : 0) +
        post.tags.filter((t) => wanted.has(t.toLowerCase())).length * 2,
    }));
  scored.sort((a, b) => b.score - a.score || b.post.date.localeCompare(a.post.date));
  return scored.slice(0, limit).map((s) => s.post);
}

/** Most recent publish/update date across all posts (YYYY-MM-DD), if any. */
export function getLatestPostDate(): string | undefined {
  const dates = getAllPosts().map((p) => p.updatedAt || p.date);
  return dates.sort().at(-1);
}

export interface Taxonomy {
  name: string;
  slug: string;
  posts: BlogPostMeta[];
}

function groupBy(getNames: (post: BlogPostMeta) => string[]): Taxonomy[] {
  const groups = new Map<string, Taxonomy>();
  for (const post of getAllPosts()) {
    for (const name of getNames(post)) {
      const slug = taxonomySlug(name);
      if (!slug) continue;
      const group = groups.get(slug) || { name, slug, posts: [] };
      group.posts.push(post);
      groups.set(slug, group);
    }
  }
  return [...groups.values()].sort((a, b) => b.posts.length - a.posts.length || a.name.localeCompare(b.name));
}

export function getTopics(): Taxonomy[] {
  return groupBy((post) => (post.cluster ? [post.cluster] : []));
}

export function getTags(): Taxonomy[] {
  return groupBy((post) => post.tags);
}

export function isIndexable(group: Taxonomy): boolean {
  return group.posts.length >= MIN_POSTS_TO_INDEX;
}

// ---------------------------------------------------------------------------
// Table of contents (ids match the ones markdownToHtml gives headings)
// ---------------------------------------------------------------------------
