"use client";

import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ArrowUpRight, FolderOpen, X } from "lucide-react";
import { profile, ProjectItem } from "@/data/profile";
import { WaveText } from "./WaveText";
import { trackEvent } from "@/lib/analytics";

export function ProjectsSection() {
  const [activeId, setActiveId] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const previouslyFocusedRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    setMounted(true);
  }, []);

  const activeProject = profile.projects.find((p) => p.id === activeId) ?? null;

  useEffect(() => {
    if (!activeProject) return;
    previouslyFocusedRef.current = document.activeElement as HTMLElement | null;
    closeButtonRef.current?.focus();

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setActiveId(null);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      previouslyFocusedRef.current?.focus?.();
    };
  }, [activeProject]);

  return (
    <section
      id="projects"
      className="projects-section wrap section-pad measure-content"
      data-sc-act="flow"
    >
      <style>{`
        /* Clean neutral folders — even hover light-up on all sides, no clipped edges */
        .projects-section .project-folder {
          overflow: visible !important;
        }
        .projects-section .project-folder.ac-loupe::after {
          display: none !important;
        }
        .projects-section .project-folder .folder-back {
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.24)) !important;
          transition: border-color 0.22s ease, box-shadow 0.22s ease !important;
        }
        .projects-section .project-folder:hover .folder-back,
        .projects-section .project-folder[aria-expanded="true"] .folder-back {
          border-color: color-mix(in oklab, var(--sc-ink) 75%, transparent) !important;
          box-shadow: 0 0 22px color-mix(in oklab, var(--sc-ink) 14%, transparent) !important;
        }
        .projects-section .project-folder .folder-front,
        .projects-section .project-folder:nth-child(n) .folder-front {
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.24)) !important;
          box-shadow: 0 10px 26px rgba(0, 0, 0, 0.08) !important;
          transition: border-color 0.22s ease, box-shadow 0.22s ease, transform 0.22s ease !important;
        }
        .projects-section .project-folder:hover .folder-front,
        .projects-section .project-folder[aria-expanded="true"] .folder-front {
          border-color: var(--sc-ink) !important;
          box-shadow: 0 0 0 1px color-mix(in oklab, var(--sc-ink) 30%, transparent), 0 0 28px color-mix(in oklab, var(--sc-ink) 16%, transparent) !important;
        }
        .projects-section .project-folder .folder-open-icon,
        .projects-section .project-folder:hover .folder-open-icon,
        .projects-section .project-folder[aria-expanded="true"] .folder-open-icon {
          color: var(--sc-ink) !important;
          border-color: var(--sc-hairline, rgba(128, 128, 128, 0.25)) !important;
          background: transparent !important;
        }

        /* Modal overlay so opening a folder pops right in front of you — no scrolling down */
        .project-modal-backdrop {
          position: fixed;
          inset: 0;
          z-index: 9999;
          background: rgba(8, 10, 14, 0.62);
          backdrop-filter: blur(8px);
          -webkit-backdrop-filter: blur(8px);
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 24px 16px;
          animation: projectModalFade 0.2s ease both;
        }
        @keyframes projectModalFade {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        .project-modal-dialog {
          position: relative;
          width: 100%;
          max-width: 780px;
          max-height: min(86vh, 820px);
          overflow-y: auto;
          overscroll-behavior: contain;
          -webkit-overflow-scrolling: touch;
          touch-action: pan-y;
          background: var(--sc-canvas);
          color: var(--sc-ink);
          border: 1px solid var(--sc-hairline, rgba(128, 128, 128, 0.24));
          border-radius: 16px;
          padding: 28px 30px 34px;
          box-shadow: 0 28px 80px rgba(0, 0, 0, 0.35);
          animation: projectModalPop 0.24s cubic-bezier(0.22, 1, 0.36, 1) both;
        }
        @keyframes projectModalPop {
          from { opacity: 0; transform: translateY(14px) scale(0.98); }
          to { opacity: 1; transform: translateY(0) scale(1); }
        }
        .project-modal-dialog .project-details-panel {
          margin-top: 0;
          padding: 0;
          border: none;
          background: transparent;
          box-shadow: none;
        }
        @media (max-width: 640px) {
          .project-modal-backdrop {
            align-items: center;
            padding: 16px 12px;
          }
          .project-modal-dialog {
            max-height: 82vh;
            border-radius: 16px;
            padding: 20px 18px 26px;
          }
        }
      `}</style>
      <div data-ac-reveal="out">
      <div className="projects-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: "16px", flexWrap: "wrap" }}>
        <h2>
          Built
          <br />
          with AI
        </h2>
        {profile.githubUrl ? (
          <a
            href={profile.githubUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="wave-target"
            style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
          >
            <WaveText text="GitHub" />
            <ArrowUpRight size={18} aria-hidden="true" />
          </a>
        ) : (
          profile.socials[0] && (
            <a
              href={profile.socials[0].href}
              target="_blank"
              rel="noopener noreferrer"
              className="wave-target"
              style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
            >
              <WaveText text={profile.socials[0].name} />
              <ArrowUpRight size={18} aria-hidden="true" />
            </a>
          )
        )}
      </div>

      <p className="projects-intro">{profile.projectsIntro}</p>

      <div className="project-folder-grid">
        {profile.projects.map((project, idx) => {
          const isOpen = activeId === project.id;
          return (
            <button
              key={project.id}
              type="button"
              data-folder-id={project.id}
              aria-expanded={isOpen}
              onClick={() => {
                const nextId = isOpen ? null : project.id;
                setActiveId(nextId);
                if (nextId) {
                  trackEvent("project_open", {
                    project_id: project.id,
                    project_title: project.title,
                    project_kind: project.kind,
                  });
                }
              }}
              className={`project-folder ac-loupe${isOpen ? " is-open" : ""}`}
              style={
                {
                  ["--ac-delay" as string]: `${idx * 75}ms`,
                } as React.CSSProperties
              }
            >
              <span className="folder-scene">
                <span className="folder-back" />
                <span className="folder-paper folder-paper-back">
                  <span className="folder-paper-lines" />
                </span>
                <span className="folder-paper folder-paper-preview">
                  <span className="folder-case-preview">
                    <span>{project.folderLabel}</span>
                    <strong>{project.title}</strong>
                  </span>
                </span>
                <span className="folder-paper folder-paper-front" />
                <span className="folder-front">
                  <span className="folder-front-title">{project.title}</span>
                  <span className="folder-open-icon" aria-hidden="true">
                    <FolderOpen size={16} />
                  </span>
                </span>
              </span>
              <span className="folder-caption">
                <span>{project.subtitle}</span>
                <span className="folder-caption-action">
                  {isOpen ? "Close" : project.folderAction}
                </span>
              </span>
            </button>
          );
        })}
      </div>

      {mounted &&
        activeProject &&
        createPortal(
          <div
            className="project-modal-backdrop"
            role="dialog"
            aria-modal="true"
            aria-label={activeProject.title}
            onClick={() => setActiveId(null)}
          >
            <div
              key={activeProject.id}
              className="project-modal-dialog"
              data-lenis-prevent
              onClick={(e) => e.stopPropagation()}
            >
              <div className="project-details-panel">
                <div
                  className="project-panel-toolbar"
                  style={{
                    display: "flex",
                    justifyContent: "flex-end",
                    alignItems: "center",
                    marginBottom: "8px",
                  }}
                >
                  <button
                    ref={closeButtonRef}
                    type="button"
                    onClick={() => setActiveId(null)}
                    className="icon-button"
                    aria-label="Close project details"
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: "6px",
                      cursor: "pointer",
                    }}
                  >
                    <X size={18} />
                  </button>
                </div>

                <div className="project-studies">
                  {activeProject.kind === "case-study" ? (
                    <CaseStudyView project={activeProject} />
                  ) : (
                    <ShowcaseView project={activeProject} />
                  )}
                </div>
              </div>
            </div>
          </div>,
          document.body
        )}
      </div>
    </section>
  );
}

function CaseStudyView({ project }: { project: ProjectItem }) {
  return (
    <article className="project-study jaks-case-study">
      <div className="case-study-overview study-content">
        <p className="project-category">{project.category}</p>
        <h3>{project.title}</h3>
        <p className="case-study-summary">{project.summary}</p>
        {project.facts && (
          <dl className="case-study-facts">
            {project.facts.map((fact) => (
              <div key={fact.label}>
                <dt>{fact.label}</dt>
                <dd>{fact.value}</dd>
              </div>
            ))}
          </dl>
        )}
        {project.privacyNote && (
          <p className="case-study-privacy">{project.privacyNote}</p>
        )}
      </div>

      {project.narrative && (
        <div className="case-study-narrative">
          {project.narrative.map((sec) => (
            <section key={sec.title} className="case-study-section">
              <h4>{sec.title}</h4>
              {sec.paragraphs?.map((p, i) => (
                <p key={i}>{p}</p>
              ))}
              {sec.steps && (
                <ol className="case-study-delivery">
                  {sec.steps.map((step, i) => (
                    <li key={i}>{step}</li>
                  ))}
                </ol>
              )}
              {sec.bullets && (
                <ul>
                  {sec.bullets.map((b, i) => (
                    <li key={i}>{b}</li>
                  ))}
                </ul>
              )}
            </section>
          ))}
        </div>
      )}
    </article>
  );
}

function ShowcaseView({ project }: { project: ProjectItem }) {
  return (
    <article className={`project-study study-${project.id}`}>
      <div className="study-content">
        <p className="project-category">{project.category}</p>
        <h3>{project.title}</h3>
        <p>{project.summary}</p>

        {project.stack && (
          <div className="stack-list">
            {project.stack.map((tech) => (
              <span key={tech} className="stack-tag">
                {tech}
              </span>
            ))}
          </div>
        )}

        {project.highlights && project.highlights.length > 0 && (
          <details className="project-details" open>
            <summary>Project details</summary>
            <ul>
              {project.highlights.map((h, i) => (
                <li key={i}>{h}</li>
              ))}
            </ul>
          </details>
        )}

        {project.architecture && (
          <details className="project-details architecture-disclosure">
            <summary>{project.architecture.title}</summary>
            <div className="architecture-exhibit">
              {project.architecture.nodes.map((node, i) => (
                <div key={i} className="architecture-node">
                  <strong>{node.label}</strong>
                  {node.sublabel && <span>{node.sublabel}</span>}
                </div>
              ))}
              {project.architecture.note && (
                <p className="architecture-note">{project.architecture.note}</p>
              )}
            </div>
          </details>
        )}

        {project.links && project.links.length > 0 && (
          <div className="project-links">
            {project.links.map((link) => (
              <a
                key={link.label}
                href={link.href}
                target="_blank"
                rel="noopener noreferrer"
                className="wave-target"
                onClick={() =>
                  trackEvent("project_link_click", {
                    project_id: project.id,
                    link_label: link.label,
                    link_url: link.href,
                  })
                }
              >
                <WaveText text={link.label} />
                <ArrowUpRight size={16} aria-hidden="true" />
              </a>
            ))}
          </div>
        )}
      </div>

      {project.image && (
        <figure className={`project-image image-${project.id}`}>
          <img
            src={project.image}
            alt={project.imageAlt ?? project.title}
            loading="lazy"
          />
        </figure>
      )}
    </article>
  );
}
