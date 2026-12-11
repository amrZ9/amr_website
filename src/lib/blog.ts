import fs from "fs";
import path from "path";

export interface BlogPostMeta {
  slug: string;
  title: string;
  description: string;
  date: string;
  updatedAt?: string;
  author?: string;
  tags: string[];
  keywords: string[];
  primaryKeyword?: string;
  secondaryKeywords?: string[];
  searchIntent?: string;
  cluster?: string;
  contentType?: string;
  schemaType?: string;
  coverImage?: string;
  coverAlt?: string;
  /** false hides the description under the title (it still feeds search engines and link previews). */
  showDescription?: boolean;
  readingTime: string;
  wordCount: number;
  published: boolean;
}

export interface BlogPost extends BlogPostMeta {
  content: string;
}

const BLOG_DIR = path.join(process.cwd(), "content", "blog");

type FrontmatterValue = string | string[] | boolean;

function parseScalar(value: string): string {
  // Values written by the automation are JSON-encoded strings, which also covers
  // escaped quotes and backslashes. Hand-written values fall back to quote stripping.
  if (value.startsWith('"') && value.endsWith('"')) {
    try {
      const parsed = JSON.parse(value);
      if (typeof parsed === "string") return parsed;
    } catch {
      /* fall through */
    }
  }
  return value.replace(/^["']|["']$/g, "");
}

function parseArray(value: string): string[] {
  try {
    const parsed = JSON.parse(value);
    if (Array.isArray(parsed)) return parsed.map((item) => String(item).trim()).filter(Boolean);
  } catch {
    /* fall through to the lenient parser */
  }
  const inner = value.slice(1, -1).trim();
  if (!inner) return [];
  return inner
    .split(",")
    .map((item) => item.trim().replace(/^["']|["']$/g, ""))
    .filter(Boolean);
}

function parseFrontmatter(raw: string): {
  data: Record<string, FrontmatterValue>;
  content: string;
} {
  const match = raw.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  if (!match) {
    return { data: {}, content: raw.trim() };
  }

  const [, frontmatterBlock, body] = match;
  const data: Record<string, FrontmatterValue> = {};

  for (const line of frontmatterBlock.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;

    const colonIdx = trimmed.indexOf(":");
    if (colonIdx === -1) continue;

    const key = trimmed.slice(0, colonIdx).trim();
    const value = trimmed.slice(colonIdx + 1).trim();

    if (value.startsWith("[") && value.endsWith("]")) {
      data[key] = parseArray(value);
    } else if (value === "true" || value === "false") {
      data[key] = value === "true";
    } else {
      data[key] = parseScalar(value);
    }
  }

  return { data, content: body.trim() };
}

function countWords(text: string): number {
  return text.trim().split(/\s+/).filter(Boolean).length;
}

function estimateReadingTime(words: number): string {
  const minutes = Math.max(1, Math.ceil(words / 220));
  return `${minutes} min read`;
}

function toMeta(slug: string, data: Record<string, FrontmatterValue>, content: string): BlogPostMeta {
  const str = (key: string) => (data[key] ? String(data[key]) : undefined);
  const arr = (key: string) => (Array.isArray(data[key]) ? (data[key] as string[]) : undefined);
  const words = countWords(content);

  return {
    slug,
    title: String(data.title || slug),
    description: String(data.description || ""),
    date: String(data.date || new Date().toISOString().slice(0, 10)),
    updatedAt: str("updatedAt"),
    author: str("author"),
    tags: arr("tags") || [],
    keywords: arr("keywords") || [],
    primaryKeyword: str("primaryKeyword"),
    secondaryKeywords: arr("secondaryKeywords"),
    searchIntent: str("searchIntent"),
    cluster: str("cluster"),
    contentType: str("contentType"),
    schemaType: str("schemaType"),
    coverImage: str("coverImage"),
    coverAlt: str("coverAlt"),
    showDescription: data.showDescription !== false,
    readingTime: estimateReadingTime(words),
    wordCount: words,
    published: data.published !== false,
  };
}

function readPostFile(filePath: string, slug: string): BlogPost {
  const raw = fs.readFileSync(filePath, "utf8");
  const { data, content } = parseFrontmatter(raw);
  return { ...toMeta(slug, data, content), content };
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

export function formatPostDate(dateStr: string): string {
  const parsed = new Date(`${dateStr}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return dateStr;
  return parsed.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

// ---------------------------------------------------------------------------
// Markdown → HTML (small, dependency-free, safe-by-default renderer)
// ---------------------------------------------------------------------------

const SITE_HOSTS = ["amrz9.com", "www.amrz9.com"];

function escapeHtml(str: string): string {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function isInternalUrl(url: string): boolean {
  if (url.startsWith("/") || url.startsWith("#")) return true;
  try {
    return SITE_HOSTS.includes(new URL(url).hostname);
  } catch {
    return false;
  }
}

function slugifyHeading(text: string): string {
  return text
    .toLowerCase()
    .replace(/<[^>]+>/g, "")
    .replace(/&[a-z]+;/g, "")
    .replace(/[^a-z0-9\s-]/g, "")
    .trim()
    .replace(/\s+/g, "-")
    .slice(0, 80);
}

function renderInline(text: string): string {
  // Pull inline code out first so nothing inside it is treated as markup.
  const codeSpans: string[] = [];
  let out = text.replace(/`([^`]+)`/g, (_, code: string) => {
    codeSpans.push(`<code>${escapeHtml(code)}</code>`);
    return `\u0000${codeSpans.length - 1}\u0000`;
  });

  out = escapeHtml(out);

  // Images: ![alt](url) — only http(s) or site-relative sources
  out = out.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (match, alt: string, url: string) => {
    if (!/^(https?:\/\/|\/)/i.test(url)) return alt;
    return `<img src="${url}" alt="${alt}" class="blog-inline-image" loading="lazy" />`;
  });

  // Links: [label](url) — only safe schemes; external links open in a new tab
  out = out.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label: string, url: string) => {
    const trimmed = url.trim();
    if (!/^(https?:\/\/|mailto:|\/|#)/i.test(trimmed)) return label;
    if (isInternalUrl(trimmed)) return `<a href="${trimmed}">${label}</a>`;
    return `<a href="${trimmed}" target="_blank" rel="noopener noreferrer">${label}</a>`;
  });

  out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  out = out.replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
  out = out.replace(/~~([^~]+)~~/g, "<del>$1</del>");

  return out.replace(/\u0000(\d+)\u0000/g, (_, idx: string) => codeSpans[Number(idx)]);
}

const LIST_ITEM = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/;

function indentOf(line: string): number {
  return line.replace(/\t/g, "    ").match(/^ */)![0].length;
}

/** Parses a (possibly nested) list starting at `start`. Returns HTML and next index. */
function renderList(lines: string[], start: number): { html: string; next: number } {
  const first = lines[start].match(LIST_ITEM)!;
  const baseIndent = indentOf(lines[start]);
  const ordered = /\d/.test(first[2]);
  const tag = ordered ? "ol" : "ul";
  const items: string[] = [];
  let i = start;

  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      // A blank line ends the list unless the next line continues it.
      const nextLine = lines[i + 1];
      if (nextLine && LIST_ITEM.test(nextLine) && indentOf(nextLine) >= baseIndent) {
        i++;
        continue;
      }
      break;
    }
    const m = line.match(LIST_ITEM);
    const indent = indentOf(line);
    if (!m || indent < baseIndent) break;
    if (indent > baseIndent) {
      // Nested list belongs to the previous item.
      const nested = renderList(lines, i);
      if (items.length) {
        items[items.length - 1] = items[items.length - 1].replace(/<\/li>$/, `${nested.html}</li>`);
      } else {
        items.push(`<li>${nested.html}</li>`);
      }
      i = nested.next;
      continue;
    }
    if (/\d/.test(m[2]) !== ordered) break;
    const task = m[3].match(/^\[([ xX])\]\s+(.*)$/);
    const body = task
      ? `<input type="checkbox" disabled${task[1].trim() ? " checked" : ""} /> ${renderInline(task[2])}`
      : renderInline(m[3]);
    items.push(`<li>${body}</li>`);
    i++;
  }

  return { html: `<${tag}>${items.join("")}</${tag}>`, next: i };
}

function splitTableRow(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split(/(?<!\\)\|/)
    .map((cell) => cell.trim().replace(/\\\|/g, "|"));
}

const TABLE_SEPARATOR = /^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?$/;

export function markdownToHtml(markdown: string): string {
  const lines = markdown.split(/\r?\n/);
  const blocks: string[] = [];
  const usedIds = new Set<string>();
  let i = 0;

  const uniqueId = (text: string) => {
    const base = slugifyHeading(text) || "section";
    let id = base;
    let n = 2;
    while (usedIds.has(id)) id = `${base}-${n++}`;
    usedIds.add(id);
    return id;
  };

  while (i < lines.length) {
    const raw = lines[i];
    const line = raw.trim();

    if (!line) {
      i++;
      continue;
    }

    // Fenced code block
    const fence = line.match(/^(```|~~~)\s*([\w+-]*)\s*$/);
    if (fence) {
      const codeLines: string[] = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith(fence[1])) {
        codeLines.push(lines[i]);
        i++;
      }
      i++; // closing fence
      const lang = fence[2] ? ` class="language-${escapeHtml(fence[2])}"` : "";
      blocks.push(`<pre class="blog-code"><code${lang}>${escapeHtml(codeLines.join("\n"))}</code></pre>`);
      continue;
    }

    // Horizontal rule
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(line)) {
      blocks.push("<hr />");
      i++;
      continue;
    }

    // Headings (# and ## both become h2: the page title is the only h1)
    const headingMatch = line.match(/^(#{1,6})\s+(.+?)\s*#*$/);
    if (headingMatch) {
      const level = Math.min(4, Math.max(2, headingMatch[1].length));
      const inner = renderInline(headingMatch[2]);
      blocks.push(`<h${level} id="${uniqueId(headingMatch[2])}">${inner}</h${level}>`);
      i++;
      continue;
    }

    // Standalone image
    const imgMatch = line.match(/^!\[([^\]]*)\]\(([^)\s]+)\)$/);
    if (imgMatch && /^(https?:\/\/|\/)/i.test(imgMatch[2])) {
      const alt = escapeHtml(imgMatch[1]);
      const src = escapeHtml(imgMatch[2]);
      blocks.push(
        `<figure class="blog-figure"><img src="${src}" alt="${alt}" loading="lazy" />${
          alt ? `<figcaption>${alt}</figcaption>` : ""
        }</figure>`
      );
      i++;
      continue;
    }

    // Table: header row followed by a separator row
    if (line.includes("|") && i + 1 < lines.length && TABLE_SEPARATOR.test(lines[i + 1].trim())) {
      const header = splitTableRow(line);
      const aligns = splitTableRow(lines[i + 1]).map((cell) =>
        cell.startsWith(":") && cell.endsWith(":") ? "center" : cell.endsWith(":") ? "right" : ""
      );
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().includes("|") && lines[i].trim()) {
        rows.push(splitTableRow(lines[i]));
        i++;
      }
      const cellAttr = (idx: number) => (aligns[idx] ? ` style="text-align:${aligns[idx]}"` : "");
      const thead = `<thead><tr>${header.map((c, idx) => `<th${cellAttr(idx)}>${renderInline(c)}</th>`).join("")}</tr></thead>`;
      const tbody = `<tbody>${rows
        .map((row) => `<tr>${header.map((_, idx) => `<td${cellAttr(idx)}>${renderInline(row[idx] || "")}</td>`).join("")}</tr>`)
        .join("")}</tbody>`;
      blocks.push(`<div class="blog-table-wrap"><table>${thead}${tbody}</table></div>`);
      continue;
    }

    // Blockquote
    if (line.startsWith(">")) {
      const quoteLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
        i++;
      }
      const paragraphs = quoteLines
        .join("\n")
        .split(/\n\s*\n/)
        .map((p) => `<p>${renderInline(p.replace(/\n/g, " "))}</p>`)
        .join("");
      blocks.push(`<blockquote>${paragraphs}</blockquote>`);
      continue;
    }

    // Lists (ordered, unordered, nested, task lists)
    if (LIST_ITEM.test(raw)) {
      const { html, next } = renderList(lines, i);
      blocks.push(html);
      i = next;
      continue;
    }

    // Paragraph
    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() !== "" &&
      !/^(#{1,6}\s+|>|```|~~~|-{3,}$|\*{3,}$|_{3,}$|!\[)/.test(lines[i].trim()) &&
      !LIST_ITEM.test(lines[i]) &&
      !(lines[i].includes("|") && i + 1 < lines.length && TABLE_SEPARATOR.test(lines[i + 1].trim()))
    ) {
      paraLines.push(lines[i].trim());
      i++;
    }
    if (paraLines.length === 0) {
      // Defensive: never loop forever on an unrecognised line.
      blocks.push(`<p>${renderInline(line)}</p>`);
      i++;
      continue;
    }
    blocks.push(`<p>${renderInline(paraLines.join(" "))}</p>`);
  }

  return collapseSources(blocks).join("\n");
}

/** A "Sources" or "References" section becomes a bullet list showing the first few links, with the
 * rest behind "Read more". Works for links written as a list or one per paragraph. */
function collapseSources(blocks: string[], visible = 3): string[] {
  const start = blocks.findIndex((b) => /^<h2 id="[^"]*">(Sources|References|Further reading)<\/h2>$/i.test(b));
  if (start === -1) return blocks;
  let end = start + 1;
  while (end < blocks.length && !blocks[end].startsWith("<h2")) end++;
  const section = blocks.slice(start + 1, end).join("\n");
  const items: string[] = [];
  for (const match of section.matchAll(/<(?:p|li)>([\s\S]*?)<\/(?:p|li)>/g)) {
    const inner = match[1].trim();
    if (inner && !inner.startsWith("<ul") && !inner.startsWith("<ol")) items.push(`<li>${inner}</li>`);
  }
  if (items.length === 0) return blocks;
  const shown = `<ul class="blog-sources">${items.slice(0, visible).join("")}</ul>`;
  const rest = items.slice(visible);
  const more = rest.length
    ? `<details class="blog-sources-more"><summary>Read more <span>(${rest.length} more)</span></summary>` +
      `<ul class="blog-sources">${rest.join("")}</ul></details>`
    : "";
  return [...blocks.slice(0, start + 1), shown + more, ...blocks.slice(end)];
}

// ---------------------------------------------------------------------------
// Topics (post "cluster") and tags
// ---------------------------------------------------------------------------

/** Topic/tag archive pages with fewer posts than this are noindexed and left out
 * of the sitemap, so thin pages never compete with the posts themselves. */
export const MIN_POSTS_TO_INDEX = 2;

export interface Taxonomy {
  name: string;
  slug: string;
  posts: BlogPostMeta[];
}

export function taxonomySlug(name: string): string {
  return name
    .toLowerCase()
    .replace(/&/g, " and ")
    .normalize("NFKD")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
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

export interface TocItem {
  id: string;
  text: string;
  level: 2 | 3;
}

export function extractToc(markdown: string): TocItem[] {
  const used = new Set<string>();
  const items: TocItem[] = [];
  let inFence = false;
  for (const raw of markdown.split(/\r?\n/)) {
    const line = raw.trim();
    if (/^(```|~~~)/.test(line)) inFence = !inFence;
    if (inFence) continue;
    const match = line.match(/^(#{1,6})\s+(.+?)\s*#*$/);
    if (!match) continue;
    const base = slugifyHeading(match[2]) || "section";
    let id = base;
    let n = 2;
    while (used.has(id)) id = `${base}-${n++}`;
    used.add(id);
    const level = Math.min(4, Math.max(2, match[1].length));
    if (level > 3) continue;
    const text = match[2].replace(/[*_`~]/g, "").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1");
    items.push({ id, text, level: level as 2 | 3 });
  }
  return items;
}
