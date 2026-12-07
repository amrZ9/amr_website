import React from "react";
import type { Metadata } from "next";
import { SubPageShell } from "@/components/SubPageShell";
import { EducationSection } from "@/components/EducationSection";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Education | Amr Ahmed A.Aziz",
  description:
    "Academic background of Amr Ahmed A.Aziz — MBA in Marketing from AASTMT and Bachelor of Business Administration from Helwan University.",
  path: "/education",
});

export default function EducationPage() {
  return (
    <SubPageShell>
      <h1 className="sr-only">Education &amp; Certifications — Amr Ahmed A.Aziz</h1>
      <EducationSection />
    </SubPageShell>
  );
}
