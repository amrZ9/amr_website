import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { TaxonomyPage } from "@/components/TaxonomyPage";
import { profile } from "@/data/profile";
import { getTopics, isIndexable } from "@/lib/blog";
import { buildPageMetadata } from "@/lib/seo";

export const dynamicParams = false;

export function generateStaticParams() {
  return getTopics().map((group) => ({ topic: group.slug }));
}

function find(slug: string) {
  return getTopics().find((group) => group.slug === slug);
}

export async function generateMetadata({ params }: { params: Promise<{ topic: string }> }): Promise<Metadata> {
  const { topic } = await params;
  const group = find(topic);
  if (!group) return {};
  const metadata = buildPageMetadata({
    title: `${group.name} | Blog | ${profile.fullName}`,
    description: `${group.posts.length} ${group.posts.length === 1 ? "post" : "posts"} by ${profile.fullName} about ${group.name}: ${group.posts
      .slice(0, 3)
      .map((p) => p.title)
      .join("; ")}`.slice(0, 158),
    path: `/blog/topic/${group.slug}`,
  });
  // Thin archives stay out of search until they have enough posts.
  return isIndexable(group) ? metadata : { ...metadata, robots: { index: false, follow: true } };
}

export default async function TopicPage({ params }: { params: Promise<{ topic: string }> }) {
  const { topic } = await params;
  const group = find(topic);
  if (!group) notFound();
  return <TaxonomyPage group={group} kind="topic" />;
}
