import React from "react";
import type { Metadata } from "next";
import { SubPageShell } from "@/components/SubPageShell";
import { AboutPageContent } from "@/components/about/AboutPageContent";
import "./about.css";

export const metadata: Metadata = {
  title: "About | Amr Ahmed",
  description:
    "About Amr Ahmed A.Aziz: founder and growth marketer in Egypt. Built BetyChef and Egy-V, now leading growth at DAZU.",
  alternates: {
    canonical: "/about",
  },
  openGraph: {
    url: "/about",
    title: "About | Amr Ahmed",
    description:
      "About Amr Ahmed A.Aziz: founder and growth marketer in Egypt. Built BetyChef and Egy-V, now leading growth at DAZU.",
  },
};

export default function AboutPage() {
  return (
    <SubPageShell>
      <AboutPageContent />
    </SubPageShell>
  );
}
