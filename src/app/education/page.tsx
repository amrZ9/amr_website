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
};

export default function EducationPage() {
  return (
    <SubPageShell>
      <EducationSection />
    </SubPageShell>
  );
}
