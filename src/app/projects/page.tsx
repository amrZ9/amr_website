import React from "react";
import type { Metadata } from "next";
import { SubPageShell } from "@/components/SubPageShell";
import { ProjectsSection } from "@/components/ProjectsSection";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Projects | Amr Ahmed A.Aziz",
  description:
    "Featured ventures, growth case studies, and product builds by Amr Ahmed A.Aziz.",
  path: "/projects",
});

export default function ProjectsPage() {
  return (
    <SubPageShell>
      <h1 className="sr-only">Projects &amp; AI Builds — Amr Ahmed A.Aziz</h1>
      <ProjectsSection />
    </SubPageShell>
  );
}
