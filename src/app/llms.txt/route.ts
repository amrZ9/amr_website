import fs from "fs";
import path from "path";
import { getAllPosts } from "@/lib/blog";

export const dynamic = "force-static";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://www.amrz9.com";

// llms.txt = the hand-written profile in content/llms-base.txt + an auto-generated
// list of every published post, so AI assistants can find and cite the writing.
export async function GET() {
  const base = fs.readFileSync(path.join(process.cwd(), "content", "llms-base.txt"), "utf8").trimEnd();
  const posts = getAllPosts();

  const postLines = posts.map((post) => {
    const desc = post.description ? `: ${post.description}` : "";
    return `- [${post.title}](${SITE_URL}/blog/${post.slug}) (${post.date})${desc}`;
  });

  const body = posts.length
    ? `${base}\n\n## Blog Posts\n${postLines.join("\n")}\n\nRSS feed: ${SITE_URL}/rss.xml\n`
    : `${base}\n`;

  return new Response(body, {
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}
