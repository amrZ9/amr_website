import React from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ArrowUpRight } from "lucide-react";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { NewsletterBox } from "@/components/NewsletterBox";
import { profile } from "@/data/profile";
import {
  extractToc,
  formatPostDate,
  getAllPosts,
  getPostBySlug,
  getRelatedPosts,
  markdownToHtml,
  taxonomySlug,
} from "@/lib/blog";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://www.amrz9.com";

export function generateStaticParams() {
  return getAllPosts().map((post) => ({ slug: post.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const post = getPostBySlug(slug);
  if (!post) {
    return { title: `Not Found | ${profile.fullName}` };
  }

  const authorName = post.author || profile.fullName;
  const mergedKeywords = Array.from(
    new Set([
      ...(post.primaryKeyword ? [post.primaryKeyword] : []),
      ...(post.secondaryKeywords || []),
      ...post.keywords,
      ...post.tags,
    ])
  );
  const canonicalUrl = `${SITE_URL}/blog/${post.slug}`;
  const ogImage = post.coverImage || `/blog/${post.slug}/og.png`;

  return {
    title: `${post.title} | ${profile.fullName}`,
    description: post.description,
    keywords: mergedKeywords,
    authors: [{ name: authorName }],
    alternates: {
      canonical: canonicalUrl,
    },
    openGraph: {
      title: post.title,
      description: post.description,
      type: "article",
      publishedTime: post.date,
      modifiedTime: post.updatedAt || post.date,
      authors: [authorName],
      tags: post.tags,
      url: canonicalUrl,
      images: [
        {
          url: ogImage,
          width: 1200,
          height: 630,
          alt: post.coverAlt || post.title,
        },
      ],
    },
    twitter: {
      card: "summary_large_image",
      title: post.title,
      description: post.description,
      creator: "@Amr_z9",
      images: [ogImage],
    },
  };
}

export default async function BlogPostPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const post = getPostBySlug(slug);
  if (!post) notFound();

  const htmlContent = markdownToHtml(post.content);
  // Leave out a heading that only repeats the post's title (common in text pasted from other tools).
  const sameText = (a: string, b: string) =>
    a.replace(/[^a-z0-9]/gi, "").toLowerCase() === b.replace(/[^a-z0-9]/gi, "").toLowerCase();
  const toc = extractToc(post.content).filter((item) => !sameText(item.text, post.title));
  const showToc = toc.filter((item) => item.level === 2).length >= 3;
  const wasUpdated = Boolean(post.updatedAt && post.updatedAt > post.date);
  const related = getRelatedPosts(post.slug, post.tags, 3, post.cluster);

  const authorName = post.author || profile.fullName;
  const allKeywords = Array.from(
    new Set([
      ...(post.primaryKeyword ? [post.primaryKeyword] : []),
      ...(post.secondaryKeywords || []),
      ...post.keywords,
    ])
  );

  const postUrl = `${SITE_URL}/blog/${post.slug}`;
  const imageUrl = post.coverImage
    ? new URL(post.coverImage, SITE_URL).toString()
    : `${postUrl}/og.png`;

  const jsonLd = {
    "@context": "https://schema.org",
    "@type": post.schemaType || "BlogPosting",
    headline: post.title,
    description: post.description,
    image: [imageUrl],
    datePublished: post.date,
    dateModified: post.updatedAt || post.date,
    keywords: allKeywords.join(", "),
    wordCount: post.wordCount,
    inLanguage: "en",
    ...(post.cluster ? { articleSection: post.cluster } : {}),
    url: postUrl,
    mainEntityOfPage: { "@type": "WebPage", "@id": postUrl },
    author: {
      "@type": "Person",
      "@id": `${SITE_URL}/#person`,
      name: authorName,
      url: `${SITE_URL}/about`,
    },
    publisher: {
      "@type": "Person",
      "@id": `${SITE_URL}/#person`,
      name: profile.fullName,
      url: SITE_URL,
    },
    isPartOf: { "@id": `${SITE_URL}/#website` },
  };

  const breadcrumbLd = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "Home", item: `${SITE_URL}/` },
      { "@type": "ListItem", position: 2, name: "Blog", item: `${SITE_URL}/blog` },
      { "@type": "ListItem", position: 3, name: post.title, item: postUrl },
    ],
  };

  // Escape "<" so frontmatter text can never close the <script> tag.
  const safeJson = (data: unknown) => JSON.stringify(data).replace(/</g, "\\u003c");

  return (
    <>
      <Header />
      <main className="blog-main">
        <article className="blog-article-wrap">
          <script
            type="application/ld+json"
            dangerouslySetInnerHTML={{ __html: safeJson(jsonLd) }}
          />
          <script
            type="application/ld+json"
            dangerouslySetInnerHTML={{ __html: safeJson(breadcrumbLd) }}
          />

          <Link href="/blog" className="blog-back-link">
            <ArrowLeft size={16} aria-hidden="true" />
            <span>All articles</span>
          </Link>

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

          <div
            className="blog-prose"
            dangerouslySetInnerHTML={{ __html: htmlContent }}
          />

          <NewsletterBox source={`/blog/${post.slug}`} />

          <aside className="blog-author-box" aria-label="About the author">
            <img
              src={profile.portraitImage}
              alt={profile.portraitAlt}
              width={72}
              height={72}
              loading="lazy"
              className="blog-author-photo"
            />
            <div>
              <strong>
                <Link href="/about" rel="author">{authorName}</Link>
              </strong>
              <p>
                Growth &amp; Marketing Strategist, founder of BetyChef and Egy-V. Writes honest
                takes on films, football, games, tech, culture and anything worth an opinion.
              </p>
              <div className="blog-author-links">
                <Link href="/about" className="text-link">
                  <span>About Amr</span>
                </Link>
                <a href="https://www.linkedin.com/in/amr-z9/" className="text-link" target="_blank" rel="noopener noreferrer me">
                  <span>LinkedIn</span>
                </a>
                <Link href="/#contact" className="text-link">
                  <span>Get in touch</span>
                  <ArrowUpRight size={16} aria-hidden="true" />
                </Link>
              </div>
            </div>
          </aside>

          {related.length > 0 && (
            <section className="blog-related" aria-label="More articles">
              <h2>More from the blog</h2>
              <div className="blog-related-grid">
                {related.map((item) => (
                  <Link
                    key={item.slug}
                    href={`/blog/${item.slug}`}
                    className="blog-related-card"
                  >
                    <span>
                      {formatPostDate(item.date)} · {item.readingTime}
                    </span>
                    <strong>{item.title}</strong>
                  </Link>
                ))}
              </div>
            </section>
          )}
        </article>
      </main>
      <Footer />
    </>
  );
}
