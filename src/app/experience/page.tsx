import React from "react";
import type { Metadata } from "next";
import { SubPageShell } from "@/components/SubPageShell";
import { ExperienceSection } from "@/components/ExperienceSection";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Experience | Amr Ahmed A.Aziz",
  description:
    "Career roadmap and leadership experience of Amr Ahmed A.Aziz across DAZU, BetyChef, Egy-V, and more.",
  path: "/experience",
});

export default function ExperiencePage() {
  return (
    <SubPageShell>
      <h1 className="sr-only">Experience &amp; Ventures — Amr Ahmed A.Aziz</h1>
      <ExperienceSection />
    </SubPageShell>
  );
}
