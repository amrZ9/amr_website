import React from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { profile } from "@/data/profile";

export const metadata: Metadata = {
  title: "Privacy | Amr Ahmed",
  description: "Privacy notice for amrz9.com, the personal website of Amr Ahmed A.Aziz.",
  alternates: {
    canonical: "/privacy",
  },
  openGraph: {
    url: "/privacy",
    title: "Privacy | Amr Ahmed",
    description: "Privacy notice for amrz9.com, the personal website of Amr Ahmed A.Aziz.",
  },
};

export default function PrivacyPage() {
  return (
    <main className="F9D64a_privacy">
      <h1>Privacy</h1>
      <p>
        This personal portfolio and biography website for {profile.fullName}{" "}
        uses Google Analytics 4 to understand aggregated traffic and site
        interactions. It does not sell personal data.
      </p>
      <p>
        If you reach out via email ({profile.email}), your message is used
        solely to respond to your inquiry.
      </p>
      <p>
        <Link href="/">← Back to home</Link>
      </p>
    </main>
  );
}
