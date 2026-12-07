import React from "react";
import Link from "next/link";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { BlogPostList, TopicNav } from "@/components/BlogPostList";
import { getTopics, type Taxonomy } from "@/lib/blog";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://www.amrz9.com";

export function TaxonomyPage({
  group,
  kind,
}: {
  group: Taxonomy;
  kind: "topic" | "tag";
}) {
  const path = `/blog/${kind}/${group.slug}`;
  const jsonLd = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "CollectionPage",
        "@id": `${SITE_URL}${path}`,
        url: `${SITE_URL}${path}`,
        name: `${group.name} — Blog`,
        isPartOf: { "@id": `${SITE_URL}/#website` },
        about: group.name,
        mainEntity: {
          "@type": "ItemList",
          itemListElement: group.posts.map((post, idx) => ({
            "@type": "ListItem",
            position: idx + 1,
            url: `${SITE_URL}/blog/${post.slug}`,
            name: post.title,
          })),
        },
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Home", item: `${SITE_URL}/` },
          { "@type": "ListItem", position: 2, name: "Blog", item: `${SITE_URL}/blog` },
          { "@type": "ListItem", position: 3, name: group.name, item: `${SITE_URL}${path}` },
        ],
      },
    ],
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
            <nav className="blog-crumbs" aria-label="Breadcrumb">
              <Link href="/blog">Blog</Link> <span aria-hidden="true">/</span>{" "}
              <span>{kind === "topic" ? "Topic" : "Tag"}</span>
            </nav>
            <h1>{group.name}.</h1>
            <p className="blog-hero-lead">
              {group.posts.length} {group.posts.length === 1 ? "post" : "posts"}{" "}
              {kind === "topic" ? "on" : "tagged"} {group.name.toLowerCase()}.
            </p>
            <TopicNav topics={getTopics()} active={kind === "topic" ? group.slug : undefined} />
          </section>
          <BlogPostList posts={group.posts} />
        </div>
      </main>
      <Footer />
    </>
  );
}
