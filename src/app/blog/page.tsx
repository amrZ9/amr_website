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
    "Opinions, growth strategy notes, and founder lessons from Amr Ahmed A.Aziz — on building products, marketing, and shipping ideas.",
  path: "/blog",
});

export default function BlogIndexPage() {
  const posts = getAllPosts();
  const topics = getTopics();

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
            <span className="blog-eyebrow">/ Journal · Opinions · Growth</span>
            <h1>Blog.</h1>
            <p className="blog-hero-lead">
              Unfiltered notes on growth strategy, founder lessons, and building
              products people actually use.
            </p>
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
