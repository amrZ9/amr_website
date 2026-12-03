"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  Award,
  Download,
  FileText,
  GraduationCap,
  Search,
  X,
} from "lucide-react";
import { profile } from "@/data/profile";
import {
  CERTIFICATE_CATEGORIES,
  TOTAL_CERTIFICATES,
  type CertificateItem,
} from "@/data/certificates";

export function EducationSection() {
  const [sub1, sub2] = profile.educationSubheading.split("\n");
  const [activeCategory, setActiveCategory] = useState<string>("all");
  const [query, setQuery] = useState("");
  const [showAllCerts, setShowAllCerts] = useState(false);
  const [selectedCert, setSelectedCert] = useState<CertificateItem | null>(
    null
  );

  const featuredCerts = useMemo(() => {
    const all = CERTIFICATE_CATEGORIES.flatMap((c) => c.items);
    const preferred = [
      /wharton/i,
      /virginia|darden/i,
      /google digital marketing/i,
      /meta/i,
      /google project/i,
      /google seo/i,
    ];
    const picked: CertificateItem[] = [];
    for (const pattern of preferred) {
      const match = all.find(
        (item) =>
          (pattern.test(item.issuer) || pattern.test(item.title)) &&
          !picked.some((p) => p.href === item.href)
      );
      if (match) picked.push(match);
    }
    for (const item of all) {
      if (picked.length >= 6) break;
      if (!picked.some((p) => p.href === item.href)) picked.push(item);
    }
    return picked;
  }, []);

  useEffect(() => {
    if (!selectedCert) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setSelectedCert(null);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [selectedCert]);

  const filteredCategories = useMemo(() => {
    const q = query.trim().toLowerCase();
    return CERTIFICATE_CATEGORIES.filter(
      (cat) => activeCategory === "all" || cat.id === activeCategory
    )
      .map((cat) => ({
        ...cat,
        items: q
          ? cat.items.filter(
              (item) =>
                item.title.toLowerCase().includes(q) ||
                item.issuer.toLowerCase().includes(q)
            )
          : cat.items,
      }))
      .filter((cat) => cat.items.length > 0);
  }, [activeCategory, query]);

  const visibleCount = useMemo(
    () => filteredCategories.reduce((sum, cat) => sum + cat.items.length, 0),
    [filteredCategories]
  );

  return (
    <section
      id="education"
      className="education-section section-pad"
      data-sc-act="flow"
    >
      <style>{`
        .education-section .education-sub-col {
          display: flex;
          flex-direction: column;
          align-items: flex-start;
          gap: 16px;
        }
        .education-section .education-cv-link {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          padding: 10px 18px;
          border-radius: 999px;
          font-size: 13px;
          font-weight: 600;
          text-decoration: none;
          color: var(--sc-canvas);
          background: var(--sc-ink);
          border: 1px solid var(--sc-ink);
          transition: transform 0.2s ease, opacity 0.2s ease;
          white-space: nowrap;
        }
        .education-section .education-cv-link:hover {
          transform: translateY(-1px);
          opacity: 0.88;
        }
        .education-section .education-list {
          margin-top: 56px;
          max-width: 820px;
          display: flex;
          flex-direction: column;
          gap: 32px;
        }
        .education-section .education-card {
          display: grid;
          grid-template-columns: 44px minmax(0, 1fr);
          gap: 24px;
          padding-bottom: 32px;
          border-bottom: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.2));
          align-items: start;
        }
        .education-section .education-card:last-child {
          border-bottom: none;
          padding-bottom: 0;
        }
        .education-section .education-icon {
          width: 44px;
          height: 44px;
          border-radius: 999px;
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.28));
          display: inline-flex;
          align-items: center;
          justify-content: center;
          color: var(--sc-ink);
          background: rgba(128, 128, 128, 0.06);
          margin-top: 2px;
        }
        .education-section .education-meta {
          display: flex;
          align-items: center;
          gap: 10px;
          margin: 0 0 8px;
          font-size: 13px;
          color: var(--sc-ink-soft);
        }
        .education-section .education-badge {
          display: inline-flex;
          align-items: center;
          border-radius: 4px;
          padding: 4px 9px;
          font-size: 11px;
          font-weight: 600;
          letter-spacing: 0.02em;
          line-height: 1.3;
          color: var(--sc-ink);
          background: rgba(128, 128, 128, 0.12);
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.25));
        }
        .education-section .education-card h3 {
          margin: 0 0 8px;
          font-size: clamp(22px, 2.2vw, 30px);
          line-height: 1.2;
          letter-spacing: -0.02em;
          color: var(--sc-ink);
        }
        .education-section .education-institution {
          margin: 0 0 12px;
          font-size: 15px;
          font-weight: 500;
          color: var(--sc-ink);
        }
        .education-section .education-institution span {
          color: var(--sc-ink-soft);
          font-weight: 400;
        }
        .education-section .education-description {
          margin: 0;
          font-size: 15px;
          line-height: 1.68;
          color: var(--sc-ink-soft);
        }
        .education-section .education-highlights {
          margin: 14px 0 0;
          padding: 0;
          list-style: none;
          display: flex;
          flex-direction: column;
          gap: 8px;
        }
        .education-section .education-highlights li {
          position: relative;
          padding-left: 16px;
          font-size: 14px;
          line-height: 1.6;
          color: var(--sc-ink-soft);
        }
        .education-section .education-highlights li::before {
          content: "";
          position: absolute;
          left: 0;
          top: 9px;
          width: 5px;
          height: 5px;
          border-radius: 50%;
          background: var(--sc-ink-soft);
          opacity: 0.6;
        }

        /* ─── COURSES & CERTIFICATES ─── */
        .certs-block {
          margin-top: 84px;
          padding-top: 56px;
          border-top: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.22));
        }
        .certs-header {
          display: flex;
          flex-wrap: wrap;
          align-items: flex-end;
          justify-content: space-between;
          gap: 20px;
          margin-bottom: 28px;
        }
        .certs-title-group {
          display: flex;
          flex-direction: column;
          gap: 8px;
        }
        .certs-eyebrow {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          font-size: 12px;
          font-weight: 600;
          letter-spacing: 0.08em;
          text-transform: uppercase;
          color: var(--sc-ink-soft);
        }
        .certs-header h3 {
          margin: 0;
          font-size: clamp(28px, 3.2vw, 42px);
          letter-spacing: -0.03em;
          line-height: 1.1;
          color: var(--sc-ink);
        }
        .certs-search {
          position: relative;
          width: 100%;
          max-width: 300px;
        }
        .certs-search svg {
          position: absolute;
          left: 14px;
          top: 50%;
          transform: translateY(-50%);
          color: var(--sc-ink-soft);
          pointer-events: none;
        }
        .certs-search input {
          width: 100%;
          padding: 10px 14px 10px 38px;
          border-radius: 999px;
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.28));
          background: transparent;
          color: var(--sc-ink);
          font-size: 14px;
          outline: none;
          transition: border-color 0.2s ease;
        }
        .certs-search input:focus {
          border-color: var(--sc-ink);
        }
        .certs-filters {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          margin-bottom: 36px;
        }
        .certs-pill {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 7px 14px;
          border-radius: 999px;
          font-size: 13px;
          font-weight: 500;
          color: var(--sc-ink-soft);
          background: transparent;
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.28));
          cursor: pointer;
          transition: background 0.18s ease, color 0.18s ease, border-color 0.18s ease;
        }
        .certs-pill:hover {
          color: var(--sc-ink);
          border-color: var(--sc-ink);
        }
        .certs-pill.is-active {
          background: var(--sc-ink);
          color: var(--sc-canvas);
          border-color: var(--sc-ink);
        }
        .certs-pill-count {
          font-size: 11px;
          opacity: 0.72;
        }
        .certs-groups {
          display: flex;
          flex-direction: column;
          gap: 44px;
        }
        .certs-group-head {
          display: flex;
          align-items: baseline;
          justify-content: space-between;
          gap: 12px;
          margin-bottom: 16px;
          padding-bottom: 10px;
          border-bottom: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.2));
        }
        .certs-group-head h4 {
          margin: 0;
          font-size: clamp(18px, 1.8vw, 22px);
          font-weight: 600;
          letter-spacing: -0.02em;
          color: var(--sc-ink);
        }
        .certs-group-count {
          font-size: 12px;
          color: var(--sc-ink-soft);
          white-space: nowrap;
        }
        .certs-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
          gap: 12px;
        }
        .cert-card {
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          gap: 14px;
          padding: 16px 18px;
          border-radius: 12px;
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.22));
          background: rgba(128, 128, 128, 0.03);
          transition: border-color 0.2s ease, transform 0.2s ease, background 0.2s ease;
        }
        .cert-card:hover {
          border-color: var(--sc-ink);
          background: rgba(128, 128, 128, 0.06);
          transform: translateY(-2px);
        }
        .cert-card-issuer {
          display: inline-block;
          font-size: 11px;
          font-weight: 600;
          letter-spacing: 0.04em;
          text-transform: uppercase;
          color: var(--sc-ink-soft);
          margin-bottom: 6px;
        }
        .cert-card-title {
          margin: 0;
          font-size: 15px;
          font-weight: 600;
          line-height: 1.38;
          color: var(--sc-ink);
        }
        .cert-card-actions {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          padding-top: 10px;
          border-top: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.14));
        }
        .cert-view-btn {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 0;
          border: none;
          background: transparent;
          color: var(--sc-ink);
          font-size: 13px;
          font-weight: 600;
          cursor: pointer;
          transition: opacity 0.18s ease;
        }
        .cert-view-btn:hover {
          opacity: 0.72;
        }
        .cert-ext-link {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          width: 28px;
          height: 28px;
          border-radius: 999px;
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.25));
          color: var(--sc-ink-soft);
          text-decoration: none;
          transition: color 0.18s ease, border-color 0.18s ease;
        }
        .cert-ext-link:hover {
          color: var(--sc-ink);
          border-color: var(--sc-ink);
        }
        .certs-empty {
          padding: 40px 20px;
          text-align: center;
          color: var(--sc-ink-soft);
          font-size: 15px;
          border: 1px dashed var(--sc-hairline, rgba(128, 128, 128, 0.28));
          border-radius: 12px;
        }

        /* ─── CERTIFICATE MODAL ─── */
        .cert-modal-backdrop {
          position: fixed;
          inset: 0;
          z-index: 1000;
          background: rgba(0, 0, 0, 0.72);
          backdrop-filter: blur(6px);
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 20px;
        }
        .cert-modal {
          width: 100%;
          max-width: 920px;
          height: min(86vh, 780px);
          background: var(--sc-canvas, #111);
          color: var(--sc-ink, #fff);
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.28));
          border-radius: 16px;
          overflow: hidden;
          display: flex;
          flex-direction: column;
          box-shadow: 0 24px 70px rgba(0, 0, 0, 0.45);
        }
        .cert-modal-head {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 16px;
          padding: 14px 18px;
          border-bottom: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.22));
        }
        .cert-modal-title {
          min-width: 0;
        }
        .cert-modal-title strong {
          display: block;
          font-size: 15px;
          line-height: 1.3;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .cert-modal-title span {
          display: block;
          font-size: 12px;
          color: var(--sc-ink-soft);
        }
        .cert-modal-actions {
          display: flex;
          align-items: center;
          gap: 8px;
          flex-shrink: 0;
        }
        .cert-modal-btn {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 7px 12px;
          border-radius: 999px;
          font-size: 12px;
          font-weight: 600;
          color: var(--sc-ink);
          background: transparent;
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.3));
          text-decoration: none;
          cursor: pointer;
        }
        .cert-modal-btn:hover {
          border-color: var(--sc-ink);
        }
        .cert-modal-body {
          flex: 1;
          background: #1a1a1a;
        }
        .cert-modal-body iframe {
          width: 100%;
          height: 100%;
          border: none;
          display: block;
        }

        @media (max-width: 640px) {
          .education-section .education-card {
            grid-template-columns: 36px minmax(0, 1fr);
            gap: 16px;
          }
          .education-section .education-icon {
            width: 36px;
            height: 36px;
          }
          .certs-search {
            max-width: 100%;
          }
          .cert-modal-backdrop {
            padding: 10px;
          }
        }
      `}</style>

      <div className="wrap">
        <div className="experience-heading">
          <h2>{profile.educationHeading}</h2>
          <div className="education-sub-col">
            <p>
              {sub1}
              {sub2 && (
                <>
                  <br /> {sub2}
                </>
              )}
            </p>
            <Link href="/cv" className="education-cv-link">
              <FileText size={15} aria-hidden="true" />
              View CV
              <ArrowUpRight size={15} aria-hidden="true" />
            </Link>
          </div>
        </div>

        {/* ─── DEGREES ─── */}
        <div className="education-list">
          {profile.education.map((item) => (
            <article
              key={item.id}
              className="education-card"
              aria-labelledby={`${item.id}-title`}
            >
              <span className="education-icon" aria-hidden="true">
                <GraduationCap size={20} />
              </span>
              <div>
                <p className="education-meta">
                  {item.badge && (
                    <span className="education-badge">{item.badge}</span>
                  )}
                  <span>{item.date}</span>
                </p>
                <h3 id={`${item.id}-title`}>{item.degree}</h3>
                <p className="education-institution">
                  {item.institution}
                  {item.location && <span> · {item.location}</span>}
                </p>
                <p className="education-description">{item.description}</p>
                {item.highlights && item.highlights.length > 0 && (
                  <ul className="education-highlights">
                    {item.highlights.map((point, i) => (
                      <li key={i}>{point}</li>
                    ))}
                  </ul>
                )}
              </div>
            </article>
          ))}
        </div>

        {/* ─── COURSES & CERTIFICATES ─── */}
        <div className="certs-block" id="certificates">
          <div className="certs-header">
            <div className="certs-title-group">
              <span className="certs-eyebrow">
                <Award size={14} aria-hidden="true" />
                {TOTAL_CERTIFICATES} Verified Certificates
              </span>
              <h3>Courses &amp; Certifications.</h3>
            </div>

            <label className="certs-search" aria-label="Search certificates">
              <Search size={15} aria-hidden="true" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search course or issuer..."
              />
            </label>
          </div>

          <div
            className="certs-filters"
            role="tablist"
            aria-label="Certificate categories"
          >
            <button
              type="button"
              role="tab"
              aria-selected={activeCategory === "all"}
              className={`certs-pill${activeCategory === "all" ? " is-active" : ""}`}
              onClick={() => setActiveCategory("all")}
            >
              All
              <span className="certs-pill-count">{TOTAL_CERTIFICATES}</span>
            </button>
            {CERTIFICATE_CATEGORIES.map((cat) => (
              <button
                key={cat.id}
                type="button"
                role="tab"
                aria-selected={activeCategory === cat.id}
                className={`certs-pill${activeCategory === cat.id ? " is-active" : ""}`}
                onClick={() => setActiveCategory(cat.id)}
              >
                {cat.label}
                <span className="certs-pill-count">{cat.items.length}</span>
              </button>
            ))}
          </div>

          {filteredCategories.length === 0 ? (
            <div className="certs-empty">
              No certificates matched &ldquo;{query}&rdquo;.
            </div>
          ) : !showAllCerts && activeCategory === "all" && !query.trim() ? (
            <div className="certs-groups">
              <div className="certs-group">
                <div className="certs-group-head">
                  <h4>Featured Certifications</h4>
                  <span className="certs-group-count">
                    Showing {featuredCerts.length} of {TOTAL_CERTIFICATES}
                  </span>
                </div>

                <div className="certs-grid">
                  {featuredCerts.map((cert) => (
                    <article key={cert.href} className="cert-card">
                      <div>
                        <span className="cert-card-issuer">{cert.issuer}</span>
                        <h5 className="cert-card-title">{cert.title}</h5>
                      </div>

                      <div className="cert-card-actions">
                        <button
                          type="button"
                          className="cert-view-btn"
                          onClick={() => setSelectedCert(cert)}
                        >
                          <FileText size={14} aria-hidden="true" />
                          View certificate
                        </button>
                        <a
                          href={cert.href}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="cert-dl-btn"
                          aria-label={`Download ${cert.title}`}
                        >
                          <Download size={14} aria-hidden="true" />
                        </a>
                      </div>
                    </article>
                  ))}
                </div>

                <div style={{ marginTop: "24px" }}>
                  <button
                    type="button"
                    className="education-cv-link"
                    onClick={() => setShowAllCerts(true)}
                  >
                    View all {TOTAL_CERTIFICATES} certificates
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div className="certs-groups">
              {filteredCategories.map((cat) => (
                <div key={cat.id} className="certs-group">
                  <div className="certs-group-head">
                    <h4>{cat.label}</h4>
                    <span className="certs-group-count">
                      {cat.items.length}{" "}
                      {cat.items.length === 1 ? "certificate" : "certificates"}
                    </span>
                  </div>

                  <div className="certs-grid">
                    {cat.items.map((cert) => (
                      <article key={cert.href} className="cert-card">
                        <div>
                          <span className="cert-card-issuer">
                            {cert.issuer}
                          </span>
                          <h5 className="cert-card-title">{cert.title}</h5>
                        </div>

                        <div className="cert-card-actions">
                          <button
                            type="button"
                            className="cert-view-btn"
                            onClick={() => setSelectedCert(cert)}
                          >
                            <FileText size={14} aria-hidden="true" />
                            View certificate
                          </button>
                          <a
                            href={cert.href}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="cert-ext-link"
                            aria-label={`Open ${cert.title} PDF in new tab`}
                            title="Open PDF in new tab"
                          >
                            <ArrowUpRight size={14} aria-hidden="true" />
                          </a>
                        </div>
                      </article>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}

          {query.trim() && filteredCategories.length > 0 && (
            <p
              style={{
                marginTop: "20px",
                fontSize: "13px",
                color: "var(--sc-ink-soft)",
              }}
            >
              Showing {visibleCount} of {TOTAL_CERTIFICATES} certificates
            </p>
          )}
        </div>
      </div>

      {selectedCert && (
        <div
          className="cert-modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label={selectedCert.title}
          onClick={() => setSelectedCert(null)}
        >
          <div className="cert-modal" onClick={(e) => e.stopPropagation()}>
            <div className="cert-modal-head">
              <div className="cert-modal-title">
                <strong>{selectedCert.title}</strong>
                <span>{selectedCert.issuer}</span>
              </div>
              <div className="cert-modal-actions">
                <a
                  href={selectedCert.href}
                  download
                  className="cert-modal-btn"
                >
                  <Download size={13} aria-hidden="true" />
                  Download
                </a>
                <a
                  href={selectedCert.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="cert-modal-btn"
                >
                  Open PDF
                  <ArrowUpRight size={13} aria-hidden="true" />
                </a>
                <button
                  type="button"
                  className="cert-modal-btn"
                  onClick={() => setSelectedCert(null)}
                  aria-label="Close certificate preview"
                >
                  <X size={15} aria-hidden="true" />
                </button>
              </div>
            </div>
            <div className="cert-modal-body">
              <iframe
                src={selectedCert.href}
                title={selectedCert.title}
              />
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
