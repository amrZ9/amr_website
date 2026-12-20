import React from "react";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { formatPostDate, MIN_POSTS_TO_INDEX, type BlogPostMeta, type Taxonomy } from "@/lib/blog";

export function BlogPostList({ posts }: { posts: BlogPostMeta[] }) {
  if (posts.length === 0) {
    return <div className="blog-empty">No posts published yet. Check back soon.</div>;
  }

  return (
    <section className="blog-list" aria-label="Blog posts">
      {posts.map((post) => (
        <Link key={post.slug} href={`/blog/${post.slug}`} className="blog-card">
          <div className="blog-card-meta">
            <time dateTime={post.date}>{formatPostDate(post.date)}</time>
            <span>{post.readingTime}</span>
          </div>

          <div className="blog-card-body">
            <h2 className="blog-card-title">{post.title}</h2>
            {post.description && <p className="blog-card-desc">{post.description}</p>}
            {post.tags.length > 0 && (
              <div className="blog-tags">
                {post.tags.map((tag) => (
                  <span key={tag} className="blog-tag">
                    {tag}
                  </span>
                ))}
              </div>
            )}
          </div>

          <span className="blog-card-arrow" aria-hidden="true">
            <ArrowUpRight size={18} />
          </span>
        </Link>
      ))}
    </section>
  );
}

export function TopicNav({ topics, active }: { topics: Taxonomy[]; active?: string }) {
  if (topics.length === 0) return null;
  return (
    <nav className="blog-topic-nav" aria-label="Blog topics">
      <Link href="/blog" className="blog-topic-chip" aria-current={active ? undefined : "page"}>
        All
      </Link>
      {topics.filter((topic) => topic.posts.length >= MIN_POSTS_TO_INDEX || topic.slug === active).map((topic) => (
        <Link
          key={topic.slug}
          href={`/blog/topic/${topic.slug}`}
          className="blog-topic-chip"
          aria-current={active === topic.slug ? "page" : undefined}
        >
          {topic.name} <span>{topic.posts.length}</span>
        </Link>
      ))}
    </nav>
  );
}
