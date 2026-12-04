import React from "react";
import type { Metadata } from "next";
import { SubPageShell } from "@/components/SubPageShell";
import { EducationSection } from "@/components/EducationSection";

export const metadata: Metadata = {
  title: "Education | Amr Ahmed",
  description:
    "Academic background of Amr Ahmed A.Aziz — MBA in Marketing from AASTMT and Bachelor of Business Administration from Helwan University.",
  alternates: {
    canonical: "/education",
  },
  openGraph: {
    url: "/education",
    title: "Education | Amr Ahmed",
    description:
      "Academic background of Amr Ahmed A.Aziz — MBA in Marketing from AASTMT and Bachelor of Business Administration from Helwan University.",
  },
};

export default function EducationPage() {
  return (
    <SubPageShell>
      <h1 className="sr-only">Education &amp; Certifications — Amr Ahmed A.Aziz</h1>
      <EducationSection />
    </SubPageShell>
  );
}
