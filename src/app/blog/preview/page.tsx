import React, { Suspense } from "react";
import type { Metadata } from "next";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { DraftPreview } from "@/components/DraftPreview";

export const metadata: Metadata = {
  title: "Draft preview",
  robots: { index: false, follow: false },
};

export default function DraftPreviewPage() {
  return (
    <>
      <Header />
      <main className="blog-main">
        <article className="blog-article-wrap">
          <Suspense fallback={<p className="blog-preview-banner">Loading the draft from Notion…</p>}>
            <DraftPreview />
          </Suspense>
        </article>
      </main>
      <Footer />
    </>
  );
}
