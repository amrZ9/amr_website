import React from "react";
import Link from "next/link";
import { ArrowLeft, Download, FileText } from "lucide-react";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { profile } from "@/data/profile";

export default function CvPage() {
  return (
    <>
      <Header />
      <main id="main" className="cv-page">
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
            min-height: 44px;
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
            padding: 10px 18px;
            min-height: 44px;
            border-radius: 999px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.24));
            color: var(--sc-ink);
            background: transparent;
            transition: transform 0.2s ease, opacity 0.2s ease;
          }
          .cv-btn:hover {
            transform: translateY(-1px);
          }
          .cv-btn-primary {
            background: var(--sc-ink);
            color: var(--sc-canvas);
            border-color: var(--sc-ink);
          }
          .cv-sheet {
            max-width: 860px;
            margin: 0 auto;
            background: var(--sc-canvas);
            border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.22));
            border-radius: 16px;
            padding: 48px 52px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.08);
          }
          .cv-header {
            border-bottom: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.22));
            padding-bottom: 24px;
            margin-bottom: 32px;
          }
          .cv-header h1 {
            font-size: clamp(30px, 4.5vw, 42px);
            font-weight: 700;
            letter-spacing: -0.03em;
            line-height: 1.05;
            margin: 0 0 8px;
          }
          .cv-role {
            font-size: 17px;
            font-weight: 500;
            color: var(--sc-ink-soft);
            margin: 0 0 14px;
          }
          .cv-meta {
            display: flex;
            flex-wrap: wrap;
            gap: 8px 18px;
            font-size: 14px;
            color: var(--sc-ink-soft);
          }
          .cv-meta a {
            text-decoration: underline;
            text-underline-offset: 3px;
          }
          .cv-section {
            margin-bottom: 34px;
          }
          .cv-section:last-child {
            margin-bottom: 0;
          }
          .cv-section-title {
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
            color: var(--sc-ink-soft);
            margin: 0 0 18px;
          }
          .cv-entry {
            margin-bottom: 24px;
          }
          .cv-entry:last-child {
            margin-bottom: 0;
          }
          .cv-entry-head {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            gap: 12px;
            flex-wrap: wrap;
            margin-bottom: 6px;
          }
          .cv-entry-title {
            font-size: 17px;
            font-weight: 700;
            margin: 0;
          }
          .cv-entry-date {
            font-size: 13px;
            color: var(--sc-ink-soft);
            white-space: nowrap;
          }
          .cv-entry-desc {
            font-size: 15px;
            line-height: 1.6;
            color: var(--sc-ink-soft);
            margin: 0 0 10px;
          }
          .cv-bullets {
            margin: 0;
            padding-left: 18px;
            list-style: disc;
            display: flex;
            flex-direction: column;
            gap: 6px;
            font-size: 14px;
            line-height: 1.55;
          }
          .cv-skills-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 20px;
          }
          .cv-skill-group h3 {
            font-size: 15px;
            font-weight: 700;
            margin: 0 0 8px;
          }
          .cv-skill-tags {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
          }
          .cv-skill-tag {
            font-size: 13px;
            padding: 5px 11px;
            border-radius: 999px;
            border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.24));
          }
          @media (max-width: 680px) {
            .cv-page {
              padding: 100px 12px 60px;
            }
            .cv-sheet {
              padding: 28px 20px;
              border-radius: 12px;
            }
            .cv-skills-grid {
              grid-template-columns: 1fr;
            }
          }
        `}</style>

        <div className="cv-toolbar">
          <Link href="/" className="cv-back">
            <ArrowLeft size={16} aria-hidden="true" />
            Back to portfolio
          </Link>

          <div className="cv-downloads">
            <a
              href="/cv/Amr-Ahmed-CV.pdf"
              download="Amr-Ahmed-CV.pdf"
              className="cv-btn cv-btn-primary"
            >
              <Download size={15} aria-hidden="true" />
              Download PDF
            </a>
            <a
              href="/cv/Amr-Ahmed-CV.docx"
              download="Amr-Ahmed-CV.docx"
              className="cv-btn"
            >
              <FileText size={15} aria-hidden="true" />
              Download Word (.docx)
            </a>
          </div>
        </div>

        <article className="cv-sheet">
          <header className="cv-header">
            <h1>{profile.fullName}</h1>
            <p className="cv-role">
              {profile.rolePrimary} {profile.roleSecondary.replace(/\.$/, "")}
            </p>
            <div className="cv-meta">
              {profile.location && <span>{profile.location}</span>}
              <a href={`mailto:${profile.email}`}>{profile.email}</a>
              <a
                href="https://www.linkedin.com/in/amr-z9/"
                target="_blank"
                rel="noopener noreferrer"
              >
                linkedin.com/in/amr-z9
              </a>
              <a
                href="https://github.com/Amrz9"
                target="_blank"
                rel="noopener noreferrer"
              >
                github.com/Amrz9
              </a>
            </div>
          </header>

          <section className="cv-section">
            <h2 className="cv-section-title">Experience &amp; Ventures</h2>
            {profile.experience.map((item) => (
              <div key={item.id} className="cv-entry">
                <div className="cv-entry-head">
                  <h3 className="cv-entry-title">
                    {item.title} — {item.place}
                  </h3>
                  <span className="cv-entry-date">{item.date}</span>
                </div>
                <p className="cv-entry-desc">{item.description}</p>
                {item.highlights && item.highlights.length > 0 && (
                  <ul className="cv-bullets">
                    {item.highlights.map((h, i) => (
                      <li key={i}>{h}</li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </section>

          <section className="cv-section">
            <h2 className="cv-section-title">Education</h2>
            {profile.education.map((edu) => (
              <div key={edu.id} className="cv-entry">
                <div className="cv-entry-head">
                  <h3 className="cv-entry-title">{edu.degree}</h3>
                  <span className="cv-entry-date">{edu.date}</span>
                </div>
                <p className="cv-entry-desc">
                  {edu.institution}
                  {edu.location ? ` · ${edu.location}` : ""} — {edu.description}
                </p>
              </div>
            ))}
          </section>

          <section className="cv-section">
            <h2 className="cv-section-title">Skills &amp; Tools</h2>
            <div className="cv-skills-grid">
              {profile.skills.map((group) => (
                <div key={group.id} className="cv-skill-group">
                  <h3>{group.title}</h3>
                  <div className="cv-skill-tags">
                    {group.items.map((skill) => (
                      <span key={skill} className="cv-skill-tag">
                        {skill}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </section>
        </article>
      </main>
      <Footer compact />
    </>
  );
}
