import React from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, ArrowUpRight } from "lucide-react";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";

export const metadata: Metadata = {
  title: "Page Not Found | Amr Ahmed A.Aziz",
  description: "The page you are looking for could not be found on amrz9.com.",
};

export default function NotFound() {
  return (
    <>
      <Header />
      <main
        id="main"
        style={{
          minHeight: "72vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          padding: "120px 24px 80px",
          textAlign: "center",
        }}
      >
        <div style={{ maxWidth: "520px" }}>
          <p
            style={{
              fontSize: "13px",
              letterSpacing: "0.14em",
              textTransform: "uppercase",
              color: "var(--sc-ink-soft)",
              marginBottom: "14px",
            }}
          >
            404 · Page not found
          </p>
          <h1
            style={{
              fontSize: "clamp(36px, 6vw, 56px)",
              fontWeight: 700,
              letterSpacing: "-0.03em",
              lineHeight: 1.05,
              margin: "0 0 18px",
            }}
          >
            Nothing here.
          </h1>
          <p
            style={{
              fontSize: "16px",
              lineHeight: 1.6,
              color: "var(--sc-ink-soft)",
              margin: "0 0 32px",
            }}
          >
            The page you&apos;re looking for moved or doesn&apos;t exist. Head
            back home or explore my projects instead.
          </p>
          <div
            style={{
              display: "flex",
              gap: "12px",
              justifyContent: "center",
              flexWrap: "wrap",
            }}
          >
            <Link
              href="/"
              className="button"
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "8px",
                padding: "12px 20px",
                minHeight: "44px",
              }}
            >
              <ArrowLeft size={16} aria-hidden="true" />
              Back to home
            </Link>
            <Link
              href="/projects"
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "8px",
                padding: "12px 20px",
                minHeight: "44px",
                borderRadius: "999px",
                border: "1px solid var(--sc-hairline, rgba(128,128,128,0.28))",
              }}
            >
              Explore projects
              <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </div>
        </div>
      </main>
      <Footer compact />
    </>
  );
}
