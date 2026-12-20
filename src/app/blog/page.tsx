import React from "react";
import type { Metadata } from "next";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { BlogPostList, TopicNav } from "@/components/BlogPostList";
import { NewsletterBox } from "@/components/NewsletterBox";
import { profile } from "@/data/profile";
import { getAllPosts, getTopics } from "@/lib/blog";
import { buildPageMetadata } from "@/lib/seo";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://www.amrz9.com";

export const metadata: Metadata = buildPageMetadata({
  title: `Blog | ${profile.fullName}`,
  description:
    "Honest opinions from Amr Ahmed A.Aziz on films, football, games, tech, culture, politics and whatever else is worth a take.",
  path: "/blog",
});

export default function BlogIndexPage() {
  const posts = getAllPosts();
  const topics = getTopics();
  // The tracker: worked out at build time, so it updates with every publish.
  const totalWords = posts.reduce((sum, post) => sum + (post.wordCount || 0), 0);
  const readMinutes = posts.reduce((sum, post) => sum + (parseInt(post.readingTime, 10) || 0), 0);
  const firstDate = posts.reduce((first, post) => (post.date < first ? post.date : first), posts[0]?.date ?? "");
  const since = firstDate
    ? new Date(firstDate).toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" })
    : "";
  const stats = [
    { value: posts.length, label: posts.length === 1 ? "post published" : "posts published" },
    { value: totalWords.toLocaleString("en-US"), label: "words written" },
    { value: readMinutes, label: "minutes of reading" },
    ...(since ? [{ value: since, label: "writing since" }] : []),
  ];

  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Blog",
    "@id": `${SITE_URL}/blog#blog`,
    url: `${SITE_URL}/blog`,
    name: `${profile.fullName} — Blog`,
    inLanguage: "en",
    author: { "@id": `${SITE_URL}/#person` },
    publisher: { "@id": `${SITE_URL}/#person` },
    blogPost: posts.slice(0, 20).map((post) => ({
      "@type": "BlogPosting",
      headline: post.title,
      url: `${SITE_URL}/blog/${post.slug}`,
      datePublished: post.date,
      dateModified: post.updatedAt || post.date,
    })),
  };

  return (
    <>
      <Header />
      <main className="blog-main">
        <div className="wrap">
          <script
            type="application/ld+json"
            dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }}
          />
          <section className="blog-hero">
            <span className="blog-eyebrow">/ Journal · Opinions</span>
            <h1>Blog.</h1>
            <p className="blog-hero-lead">
              Unfiltered takes on films, football, games, tech, culture and
              whatever else is worth an opinion.
            </p>
            <dl className="blog-stats" aria-label="Blog tracker">
              {stats.map((stat) => (
                <div key={stat.label} className="blog-stat">
                  <dt>{stat.label}</dt>
                  <dd>{stat.value}</dd>
                </div>
              ))}
            </dl>
            <TopicNav topics={topics} />
          </section>

          <BlogPostList posts={posts} />
          <NewsletterBox source="/blog" />
        </div>
      </main>
      <Footer />
    </>
  );
}
