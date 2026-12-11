import React from "react";
import Link from "next/link";
import { profile } from "@/data/profile";
import { extractToc, formatPostDate, markdownToHtml, taxonomySlug, type BlogPost } from "@/lib/blog-render";

/** The article itself (header, cover, "On this page", text). Shared by the live post and the draft
 * preview, so a preview always looks exactly like the published page. */
export function BlogArticleContent({ post }: { post: BlogPost }) {
  const htmlContent = markdownToHtml(post.content);
  // Leave out a heading that only repeats the post's title (common in text pasted from other tools).
  const sameText = (a: string, b: string) =>
    a.replace(/[^a-z0-9]/gi, "").toLowerCase() === b.replace(/[^a-z0-9]/gi, "").toLowerCase();
  const toc = extractToc(post.content).filter((item) => !sameText(item.text, post.title));
  const showToc = toc.filter((item) => item.level === 2).length >= 3;
  const wasUpdated = Boolean(post.updatedAt && post.updatedAt > post.date);
  const authorName = post.author || profile.fullName;

  return (
    <>
      <header className="blog-article-header">
        {post.cluster && (
          <Link href={`/blog/topic/${taxonomySlug(post.cluster)}`} className="blog-eyebrow blog-eyebrow-link">
            / {post.cluster}
          </Link>
        )}
        <div className="blog-article-meta">
          <time dateTime={post.date}>{formatPostDate(post.date)}</time>
          {wasUpdated && (
            <>
              <span>·</span>
              <span>
                Updated <time dateTime={post.updatedAt}>{formatPostDate(post.updatedAt!)}</time>
              </span>
            </>
          )}
          <span>·</span>
          <span>{post.readingTime}</span>
          <span>·</span>
          <span>
            By <Link href="/about" rel="author">{authorName}</Link>
          </span>
        </div>

        <h1>{post.title}</h1>

        {post.description && post.showDescription !== false && (
          <p className="blog-article-lead">{post.description}</p>
        )}

        {post.tags.length > 0 && (
          <div className="blog-tags">
            {post.tags.map((tag) => (
              <Link key={tag} href={`/blog/tag/${taxonomySlug(tag)}`} className="blog-tag">
                {tag}
              </Link>
            ))}
          </div>
        )}
      </header>

      {post.coverImage && (
        <figure className="blog-cover">
          <img src={post.coverImage} alt={post.coverAlt || post.title} />
        </figure>
      )}

      {showToc && (
        <nav className="blog-toc" aria-label="Table of contents">
          <details open>
            <summary>On this page</summary>
            <ol>
              {toc.map((item) => (
                <li key={item.id} className={item.level === 3 ? "blog-toc-sub" : undefined}>
                  <a href={`#${item.id}`}>{item.text}</a>
                </li>
              ))}
            </ol>
          </details>
        </nav>
      )}

      <div className="blog-prose" dangerouslySetInnerHTML={{ __html: htmlContent }} />
    </>
  );
}
