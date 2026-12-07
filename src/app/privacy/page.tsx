import React from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { profile } from "@/data/profile";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Privacy | Amr Ahmed A.Aziz",
  description: "Privacy notice for amrz9.com, the personal website of Amr Ahmed A.Aziz.",
  path: "/privacy",
});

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
        If you subscribe to the blog newsletter, your email address is stored
        privately and used only to send you new posts. You can unsubscribe at any time
        from any newsletter email, or by writing to{" "}
        {profile.email}.
      </p>
      <p>
        <Link href="/">← Back to home</Link>
      </p>
    </main>
  );
}
