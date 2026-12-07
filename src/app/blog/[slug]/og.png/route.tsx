import { ImageResponse } from "next/og";
import { profile } from "@/data/profile";
import { formatPostDate, getAllPosts, getPostBySlug } from "@/lib/blog";

// Pre-rendered at build time: one 1200×630 social card per post at /blog/<slug>/og.png
export const dynamic = "force-static";
export const dynamicParams = false;

export function generateStaticParams() {
  return getAllPosts().map((post) => ({ slug: post.slug }));
}

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ slug: string }> }
) {
  const { slug } = await params;
  const post = getPostBySlug(slug);
  if (!post) return new Response("Not found", { status: 404 });

  const title = post.title.length > 110 ? `${post.title.slice(0, 107)}…` : post.title;
  const titleSize = title.length > 70 ? 58 : title.length > 40 ? 68 : 80;
  const eyebrow = [post.cluster, ...post.tags].filter(Boolean).slice(0, 2).join("  ·  ");

  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "72px 80px",
          background: "#0b0b0c",
          color: "#f2f0ea",
          fontFamily: "sans-serif",
        }}
      >
        <div style={{ display: "flex", fontSize: 26, letterSpacing: 2, color: "#a7a49c", textTransform: "uppercase" }}>
          {eyebrow ? `/ ${eyebrow}` : "/ Blog"}
        </div>
        <div style={{ display: "flex", fontSize: titleSize, lineHeight: 1.08, letterSpacing: -2, fontWeight: 600 }}>
          {title}
        </div>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            fontSize: 26,
            color: "#a7a49c",
            borderTop: "1px solid #2a2a2d",
            paddingTop: 28,
          }}
        >
          <span style={{ color: "#f2f0ea" }}>{profile.fullName}</span>
          <span>
            amrz9.com · {formatPostDate(post.date)} · {post.readingTime}
          </span>
        </div>
      </div>
    ),
    { width: 1200, height: 630 }
  );
}
