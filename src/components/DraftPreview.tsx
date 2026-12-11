"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { BlogArticleContent } from "@/components/BlogArticleContent";
import { parsePostFile, type BlogPost } from "@/lib/blog-render";

// A private, always-fresh view of a draft in Notion. Mr. Blog sends the link (it carries a key only he
// can make). Edit the page in Notion, tap Refresh, and see exactly how it will look when published.
const BOT_URL = process.env.NEXT_PUBLIC_MR_BLOG_URL || "https://automation-umber-two.vercel.app";

export function DraftPreview() {
  const params = useSearchParams();
  const id = (params.get("id") || "").toLowerCase().replace(/[^0-9a-f]/g, "");
  const key = params.get("key") || "";
  const [post, setPost] = useState<BlogPost | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");

  const load = useCallback(async () => {
    if (id.length !== 32 || !key) {
      setState("error");
      return;
    }
    setState("loading");
    try {
      const res = await fetch(`${BOT_URL}/api/telegram?preview=${id}&key=${encodeURIComponent(key)}`, {
        cache: "no-store",
      });
      if (!res.ok) throw new Error(String(res.status));
      setPost(parsePostFile(await res.text(), "preview"));
      setState("ready");
    } catch {
      setState("error");
    }
  }, [id, key]);

  useEffect(() => {
    load();
  }, [load]);

  if (state === "error" && !post) {
    return (
      <p className="blog-preview-banner">
        This preview link doesn&apos;t work. Ask Mr. Blog for a fresh one (tap 👀 Preview on the draft).
      </p>
    );
  }

  return (
    <>
      <div className="blog-preview-banner">
        <span>
          Draft preview, straight from Notion. Only you can see it.
          {state === "error" ? " Couldn't refresh just now." : ""}
        </span>
        <button type="button" onClick={load} disabled={state === "loading"}>
          {state === "loading" ? "Loading…" : "↻ Refresh"}
        </button>
      </div>
      {post && <BlogArticleContent post={post} />}
    </>
  );
}
