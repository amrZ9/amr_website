import React from "react";
import type { Metadata } from "next";
import { SubPageShell } from "@/components/SubPageShell";
import { ProjectsSection } from "@/components/ProjectsSection";

export const metadata: Metadata = {
  title: "Projects | Amr Ahmed",
  description:
    "Featured ventures, growth case studies, and product builds by Amr Ahmed A.Aziz.",
  alternates: {
    canonical: "/projects",
  },
  openGraph: {
    url: "/projects",
    title: "Projects | Amr Ahmed",
    description:
      "Featured ventures, growth case studies, and product builds by Amr Ahmed A.Aziz.",
  },
};

export default function ProjectsPage() {
  return (
    <SubPageShell>
      <h1 className="sr-only">Projects &amp; AI Builds — Amr Ahmed A.Aziz</h1>
      <ProjectsSection />
    </SubPageShell>
  );
}
