import React from "react";
import type { Metadata } from "next";
import { SubPageShell } from "@/components/SubPageShell";
import { AboutPageContent } from "@/components/about/AboutPageContent";
import { profile } from "@/data/profile";
import { getAllPosts } from "@/lib/blog";
import { buildPageMetadata } from "@/lib/seo";
import "./about.css";

export const metadata: Metadata = buildPageMetadata({
  title: "About | Amr Ahmed A.Aziz",
  description:
    "About Amr Ahmed A.Aziz: founder and growth marketer in Egypt. Built BetyChef and Egy-V, now leading growth at DAZU.",
  path: "/about",
});

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://www.amrz9.com";

export default function AboutPage() {
  const posts = getAllPosts();
  // ProfilePage tells search engines this page is the canonical "about the author"
  // page for the Person behind the site and every blog post.
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "ProfilePage",
    "@id": `${SITE_URL}/about#profile`,
    url: `${SITE_URL}/about`,
    name: `About ${profile.fullName}`,
    inLanguage: "en",
    isPartOf: { "@id": `${SITE_URL}/#website` },
    dateModified: posts[0]?.updatedAt || posts[0]?.date,
    mainEntity: {
      "@id": `${SITE_URL}/#person`,
      "@type": "Person",
      name: profile.fullName,
      url: `${SITE_URL}/about`,
      image: `${SITE_URL}/amr-portrait.jpg`,
      description:
        "Growth & Marketing Strategist and founder (BetyChef, Egy-V) based in Giza, Egypt. MBA in Marketing (AASTMT).",
      hasCredential: [
        {
          "@type": "EducationalOccupationalCredential",
          credentialCategory: "degree",
          name: "MBA in Marketing",
          recognizedBy: {
            "@type": "CollegeOrUniversity",
            name: "Arab Academy for Science, Technology & Maritime Transport (AASTMT)",
          },
        },
      ],
      ...(posts.length
        ? { subjectOf: posts.slice(0, 10).map((p) => ({ "@type": "BlogPosting", headline: p.title, url: `${SITE_URL}/blog/${p.slug}` })) }
        : {}),
    },
  };

  return (
    <SubPageShell>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }}
      />
      <AboutPageContent />
    </SubPageShell>
  );
}
