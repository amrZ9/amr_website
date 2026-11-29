import React from "react";
import type { Metadata } from "next";
import { SubPageShell } from "@/components/SubPageShell";
import { AboutPageContent } from "@/components/about/AboutPageContent";
import "./about.css";

export const metadata: Metadata = {
  title: "About | Amr Ahmed",
  description:
    "About Amr Ahmed A. Aziz — business builder based in Egypt working across ventures, growth, marketing, and product development.",
};

export default function AboutPage() {
  return (
    <SubPageShell>
      <AboutPageContent />
    </SubPageShell>
  );
}
