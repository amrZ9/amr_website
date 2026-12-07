import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { TaxonomyPage } from "@/components/TaxonomyPage";
import { profile } from "@/data/profile";
import { getTags, isIndexable } from "@/lib/blog";
import { buildPageMetadata } from "@/lib/seo";

export const dynamicParams = false;

export function generateStaticParams() {
  return getTags().map((group) => ({ tag: group.slug }));
}

function find(slug: string) {
  return getTags().find((group) => group.slug === slug);
}

export async function generateMetadata({ params }: { params: Promise<{ tag: string }> }): Promise<Metadata> {
  const { tag } = await params;
  const group = find(tag);
  if (!group) return {};
  const metadata = buildPageMetadata({
    title: `${group.name} | Blog | ${profile.fullName}`,
    description: `${group.posts.length} ${group.posts.length === 1 ? "post" : "posts"} by ${profile.fullName} about ${group.name}: ${group.posts
      .slice(0, 3)
      .map((p) => p.title)
      .join("; ")}`.slice(0, 158),
    path: `/blog/tag/${group.slug}`,
  });
  // Thin archives stay out of search until they have enough posts.
  return isIndexable(group) ? metadata : { ...metadata, robots: { index: false, follow: true } };
}

export default async function TagPage({ params }: { params: Promise<{ tag: string }> }) {
  const { tag } = await params;
  const group = find(tag);
  if (!group) notFound();
  return <TaxonomyPage group={group} kind="tag" />;
}
