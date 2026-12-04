"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, Download, FileText } from "lucide-react";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";

export default function CvPage() {
  return (
    <>
      <Header />
      <main className="cv-page">
        <h1 className="sr-only">Curriculum Vitae — Amr Ahmed A.Aziz</h1>
        <style>{`
          .cv-page {
            min-height: 100vh;
            background: var(--sc-surface, #f8f7f4);
            color: var(--sc-ink, #141414);
            padding: 112px 16px 80px;
            font-family: var(--font-space-grotesk), system-ui, sans-serif;
            transition: background 0.25s ease, color 0.25s ease;
          }
          .cv-toolbar {
            max-width: 860px;
            margin: 0 auto 24px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 14px;
            flex-wrap: wrap;
          }
          .cv-back {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            color: var(--sc-ink-soft, #666);
            font-size: 14px;
            text-decoration: none;
            transition: color 0.2s ease;
          }
          .cv-back:hover {
            color: var(--sc-ink, #141414);
          }
          .cv-downloads {
            display: flex;
            align-items: center;
            gap: 10px;
            flex-wrap: wrap;
          }
          .cv-btn {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 9px 16px;
            border-radius: 999px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            border: 1px solid var(--sc-hairline, rgba(20, 20, 20, 0.16));
            background: transparent;
            color: var(--sc-ink, #141414);
            transition: transform 0.2s ease, background 0.2s ease, border-color 0.2s ease, color 0.2s ease;
          }
          .cv-btn:hover {
            transform: translateY(-1px);
            border-color: var(--sc-ink, #141414);
          }
          .cv-btn-primary {
            background: var(--sc-ink, #141414);
            color: var(--sc-surface, #f8f7f4);
            border-color: var(--sc-ink, #141414);
          }
          .cv-btn-primary:hover {
            opacity: 0.88;
          }
          .cv-pdf-stack {
            max-width: 860px;
            margin: 0 auto;
            display: flex;
            flex-direction: column;
            gap: 20px;
          }
          .cv-pdf-sheet {
            width: 100%;
            background: #ffffff;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 18px 50px rgba(0, 0, 0, 0.14);
            border: 1px solid var(--sc-hairline, rgba(20, 20, 20, 0.08));
          }
          .cv-pdf-sheet img {
            width: 100%;
            height: auto;
            display: block;
          }
          @media (max-width: 640px) {
            .cv-page {
              padding: 104px 10px 60px;
            }
            .cv-pdf-stack {
              gap: 12px;
            }
            .cv-pdf-sheet {
              border-radius: 4px;
            }
          }
        `}</style>

        <div className="cv-toolbar">
          <Link href="/" className="cv-back">
            <ArrowLeft size={16} />
            Back to portfolio
          </Link>

          <div className="cv-downloads">
            <a
              href="/cv/Amr-Ahmed-CV.pdf"
              download="Amr-Ahmed-CV.pdf"
              className="cv-btn cv-btn-primary"
            >
              <Download size={15} />
              Download PDF
            </a>
            <a
              href="/cv/Amr-Ahmed-CV.docx"
              download="Amr-Ahmed-CV.docx"
              className="cv-btn"
            >
              <FileText size={15} />
              Download Word (.docx)
            </a>
          </div>
        </div>

        <div className="cv-pdf-stack">
          <div className="cv-pdf-sheet">
            <img
              src="/cv/cv-page-1.png"
              alt="Amr Ahmed A.Aziz CV — Page 1"
              width={1530}
              height={1980}
            />
          </div>
          <div className="cv-pdf-sheet">
            <img
              src="/cv/cv-page-2.png"
              alt="Amr Ahmed A.Aziz CV — Page 2"
              width={1530}
              height={1980}
            />
          </div>
        </div>
      </main>
      <Footer compact />
    </>
  );
}
