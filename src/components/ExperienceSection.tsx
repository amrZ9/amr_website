"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowUpRight, ChevronDown, FileText } from "lucide-react";
import { profile } from "@/data/profile";

export function ExperienceSection() {
  const [sub1, sub2] = profile.experienceSubheading.split("\n");
  const roadmapRef = useRef<HTMLDivElement>(null);
  const [road, setRoad] = useState({ d: "", width: 1, height: 1 });
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({});

  const toggleStory = (id: string) => {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  useEffect(() => {
    const el = roadmapRef.current;
    if (!el) return;
    let dead = false;

    const measure = () => {
      if (dead) return;
      const rect = el.getBoundingClientRect();
      const markers = Array.from(
        el.querySelectorAll<HTMLElement>(".journey-stop-marker")
      ).map((m) => {
        const mr = m.getBoundingClientRect();
        return {
          x: mr.left - rect.left + mr.width / 2,
          y: mr.top - rect.top + mr.height / 2,
        };
      });

      if (markers.length < 2) return;
      let d = `M ${markers[0].x} ${markers[0].y}`;
      for (let i = 1; i < markers.length; i++) {
        const prev = markers[i - 1];
        const curr = markers[i];
        const midY = (prev.y + curr.y) / 2;
        const swing = i % 2 === 1 ? 26 : -26;
        d += ` C ${prev.x + swing} ${midY}, ${curr.x - swing} ${midY}, ${curr.x} ${curr.y}`;
      }
      setRoad({ d, width: rect.width || 1, height: rect.height || 1 });
    };

    const ro = new ResizeObserver(measure);
    ro.observe(el);
    el.querySelectorAll(".journey-stop").forEach((stop) => ro.observe(stop));

    const io = new IntersectionObserver(
      ([entry]) => {
        el.dataset.drawn = String(entry.isIntersecting);
      },
      { threshold: 0.2 }
    );
    io.observe(el);

    measure();
    if (document.fonts?.ready) {
      document.fonts.ready.then(measure);
    }

    return () => {
      dead = true;
      ro.disconnect();
      io.disconnect();
    };
  }, []);

  return (
    <section
      id="experience"
      className="experience-section section-pad"
      data-sc-act="flow"
    >
      <style>{`
        .experience-section .journey-roadmap.journey-roadmap-vertical {
          grid-template-columns: 1fr;
          gap: 44px;
          margin-top: 56px;
          padding-top: 8px;
          max-width: 820px;
        }
        .experience-section .journey-roadmap-vertical .journey-stop {
          display: grid;
          grid-template-columns: 40px minmax(0, 1fr);
          gap: 24px;
          padding-top: 0;
          align-items: start;
        }
        .experience-section .journey-roadmap-vertical .journey-stop-marker {
          margin: 4px 0 0;
          position: relative;
          z-index: 2;
        }
        .experience-section .journey-roadmap-vertical .journey-stop-content {
          padding-top: 0;
        }
        .experience-section .journey-roadmap-vertical .journey-stop h3 {
          margin-bottom: 10px;
          font-size: clamp(22px, 2.2vw, 30px);
        }
        .experience-section .journey-roadmap-vertical .journey-place {
          margin-bottom: 12px;
        }
        .experience-section .journey-badge {
          display: inline-flex;
          align-items: center;
          border-radius: 4px;
          padding: 4px 9px;
          font-size: 11px;
          font-weight: 600;
          letter-spacing: 0.02em;
          line-height: 1.3;
        }
        .experience-section .journey-badge--current {
          color: var(--sc-canvas);
          background: var(--sc-ink);
        }
        .experience-section .journey-badge--venture {
          color: #f59e0b;
          background: rgba(245, 158, 11, 0.14);
          border: 1px solid rgba(245, 158, 11, 0.35);
        }
        .experience-section .journey-badge--work {
          color: var(--sc-ink);
          background: rgba(128, 128, 128, 0.12);
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.25));
        }
        .experience-section .journey-badge--extracurricular {
          color: #38bdf8;
          background: rgba(56, 189, 248, 0.12);
          border: 1px solid rgba(56, 189, 248, 0.32);
        }
        .experience-section .journey-badge--internship {
          color: #10b981;
          background: rgba(16, 185, 129, 0.12);
          border: 1px solid rgba(16, 185, 129, 0.32);
        }
        .experience-section .journey-highlights {
          margin: 14px 0 0;
          padding: 0;
          list-style: none;
          display: flex;
          flex-direction: column;
          gap: 8px;
        }
        .experience-section .journey-highlights li {
          position: relative;
          padding-left: 16px;
          font-size: 14px;
          line-height: 1.6;
          color: var(--sc-ink-soft);
        }
        .experience-section .journey-highlights li::before {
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
        @media (max-width: 640px) {
          .experience-section .journey-roadmap-vertical .journey-stop {
            gap: 16px;
          }
        }
        .experience-section .experience-sub-col {
          display: flex;
          flex-direction: column;
          align-items: flex-start;
          gap: 16px;
        }
        .experience-section .experience-cv-link {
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
        .experience-section .experience-cv-link:hover {
          transform: translateY(-1px);
          opacity: 0.88;
        }
        .experience-section .journey-stats {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(96px, 1fr));
          gap: 4px 16px;
          margin: 4px 0 18px;
          padding: 14px 0;
          border-top: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.2));
          border-bottom: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.2));
        }
        .experience-section .journey-stat strong {
          display: block;
          font-size: clamp(22px, 2.4vw, 30px);
          font-weight: 600;
          letter-spacing: -0.03em;
          line-height: 1.1;
          color: var(--sc-ink);
        }
        .experience-section .journey-stat span {
          display: block;
          margin-top: 4px;
          font-size: 12px;
          line-height: 1.35;
          color: var(--sc-ink-soft);
        }
        .experience-section .journey-collapsible {
          position: relative;
        }
        .experience-section .journey-collapsible.is-collapsed {
          max-height: 112px;
          overflow: hidden;
          -webkit-mask-image: linear-gradient(to bottom, #000 52%, transparent 100%);
          mask-image: linear-gradient(to bottom, #000 52%, transparent 100%);
        }
        .experience-section .journey-links {
          display: flex;
          flex-wrap: wrap;
          gap: 10px;
          margin-top: 12px;
        }
        .experience-section .journey-link-pill {
          display: inline-flex;
          align-items: center;
          gap: 5px;
          padding: 5px 12px;
          border-radius: 999px;
          font-size: 12px;
          font-weight: 600;
          text-decoration: none;
          color: var(--sc-ink);
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.3));
          transition: background 0.2s ease, border-color 0.2s ease;
        }
        .experience-section .journey-link-pill:hover {
          background: rgba(128, 128, 128, 0.1);
          border-color: var(--sc-ink);
        }
        .experience-section .journey-story-paragraphs {
          display: flex;
          flex-direction: column;
          gap: 10px;
          margin-top: 10px;
        }
        .experience-section .journey-story-paragraphs p {
          margin: 0;
          font-size: 15px;
          line-height: 1.68;
          color: var(--sc-ink-soft);
        }
        .experience-section .journey-sections {
          display: flex;
          flex-direction: column;
          gap: 18px;
          margin-top: 16px;
        }
        .experience-section .journey-section {
          padding-left: 14px;
          border-left: 2px solid var(--sc-hairline, rgba(128, 128, 128, 0.25));
        }
        .experience-section .journey-section h4 {
          margin: 0;
          font-size: 16px;
          font-weight: 600;
          color: var(--sc-ink);
          line-height: 1.3;
        }
        .experience-section .journey-section-tag {
          margin: 3px 0 8px;
          font-size: 12px;
          color: var(--sc-ink-soft);
          opacity: 0.85;
        }
        .experience-section .journey-section .journey-story-paragraphs {
          margin-top: 6px;
        }
        .experience-section .journey-read-more {
          margin-top: 8px;
          display: inline-flex;
          align-items: center;
          gap: 5px;
          padding: 4px 0;
          font-size: 13px;
          font-weight: 600;
          color: var(--sc-ink);
          background: transparent;
          border: none;
          cursor: pointer;
          transition: opacity 0.2s ease;
        }
        .experience-section .journey-read-more:hover {
          opacity: 0.72;
        }
        .experience-section .journey-read-more svg {
          transition: transform 0.25s ease;
        }
        .experience-section .journey-read-more[aria-expanded="true"] svg {
          transform: rotate(180deg);
        }
      `}</style>
      <div className="wrap" data-ac-reveal="out">
        <div className="experience-heading">
          <h2>{profile.experienceHeading}</h2>
          <div className="experience-sub-col">
            <p>
              {sub1}
              {sub2 && (
                <>
                  <br /> {sub2}
                </>
              )}
            </p>
            <Link href="/cv" className="experience-cv-link">
              <FileText size={15} aria-hidden="true" />
              View CV
              <ArrowUpRight size={15} aria-hidden="true" />
            </Link>
          </div>
        </div>

        <div ref={roadmapRef} className="journey-roadmap journey-roadmap-vertical">
          <svg
            className="journey-road"
            viewBox={`0 0 ${road.width} ${road.height}`}
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <path className="journey-road-base" d={road.d} />
            <path className="journey-road-ink" d={road.d} pathLength={1} />
          </svg>

          {profile.experience.map((item, idx) => (
            <article
              key={item.id}
              className={`journey-stop ${item.variant}`}
              aria-labelledby={`${item.id}-title`}
              data-ac-stagger="out"
              style={{ ["--ac-delay" as string]: `${idx * 70}ms` }}
            >
              <span className="journey-stop-marker" aria-hidden="true">
                <span />
              </span>
              <div className="journey-stop-content">
                <p className="journey-date">
                  {item.badge && (
                    <span
                      className={`journey-badge journey-badge--${item.badgeVariant ?? "work"}`}
                    >
                      {item.badge}
                    </span>
                  )}
                  {item.date}
                </p>
                <h3 id={`${item.id}-title`}>{item.title}</h3>
                <p className="journey-place">
                  {item.place}{" "}
                  {item.location && <span>{item.location}</span>}
                </p>
                {item.stats && item.stats.length > 0 && (
                  <div className="journey-stats">
                    {item.stats.map((stat, i) => (
                      <div key={i} className="journey-stat">
                        <strong>{stat.value}</strong>
                        <span>{stat.label}</span>
                      </div>
                    ))}
                  </div>
                )}
                {(() => {
                  const hasMore =
                    (item.story && item.story.length > 0) ||
                    (item.sections && item.sections.length > 0) ||
                    (item.highlights && item.highlights.length > 0);
                  const isOpen = Boolean(expandedIds[item.id]);

                  return (
                    <>
                      <div
                        className={`journey-collapsible${
                          hasMore && !isOpen ? " is-collapsed" : ""
                        }`}
                      >
                        <p className="journey-description">{item.description}</p>
                        {item.story && item.story.length > 0 && (
                          <div className="journey-story-paragraphs">
                            {item.story.map((para, i) => (
                              <p key={i}>{para}</p>
                            ))}
                          </div>
                        )}
                        {item.sections && item.sections.length > 0 && (
                          <div className="journey-sections">
                            {item.sections.map((sec, i) => (
                              <section key={i} className="journey-section">
                                <h4>{sec.title}</h4>
                                {sec.tag && (
                                  <p className="journey-section-tag">{sec.tag}</p>
                                )}
                                <div className="journey-story-paragraphs">
                                  {sec.paragraphs.map((para, j) => (
                                    <p key={j}>{para}</p>
                                  ))}
                                </div>
                              </section>
                            ))}
                          </div>
                        )}
                        {item.highlights && item.highlights.length > 0 && (
                          <ul className="journey-highlights">
                            {item.highlights.map((point, i) => (
                              <li key={i}>{point}</li>
                            ))}
                          </ul>
                        )}
                      </div>

                      {hasMore && (
                        <button
                          type="button"
                          className="journey-read-more"
                          aria-expanded={isOpen}
                          onClick={() => toggleStory(item.id)}
                        >
                          {isOpen ? "Show less" : "Read more"}
                          <ChevronDown size={14} aria-hidden="true" />
                        </button>
                      )}

                      {item.links && item.links.length > 0 && (
                        <div className="journey-links">
                          {item.links.map((link) => (
                            <a
                              key={link.href}
                              href={link.href}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="journey-link-pill"
                            >
                              {link.label}
                              <ArrowUpRight size={13} aria-hidden="true" />
                            </a>
                          ))}
                        </div>
                      )}
                    </>
                  );
                })()}
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
