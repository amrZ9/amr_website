"use client";

import React, { useEffect, useRef, useState } from "react";
import Script from "next/script";
import { Preloader } from "./Preloader";
import { ScrollRuler } from "./ScrollRuler";
import { trackEvent } from "@/lib/analytics";

declare global {
  interface Window {
    ScrollCraft?: {
      mount: (root: HTMLElement) => {
        layout: () => void;
        destroy: () => void;
      };
    };
  }
}

export function PortfolioShell({ children }: { children: React.ReactNode }) {
  const rootRef = useRef<HTMLDivElement>(null);
  const [scriptReady, setScriptReady] = useState(false);

  useEffect(() => {
    if (typeof window !== "undefined" && window.ScrollCraft) {
      setScriptReady(true);
    }
  }, []);

  // ScrollCraft mount
  useEffect(() => {
    if (!scriptReady || !rootRef.current || !window.ScrollCraft) return;
    const instance = window.ScrollCraft.mount(rootRef.current);
    const ro = new ResizeObserver(() => instance.layout());
    rootRef.current
      .querySelectorAll(".measure-content")
      .forEach((el) => ro.observe(el));

    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onChange = () => instance.layout();
    mq.addEventListener("change", onChange);

    return () => {
      ro.disconnect();
      mq.removeEventListener("change", onChange);
      instance.destroy();
    };
  }, [scriptReady]);

  // ArtCraft optical rack-focus + stagger reveal observer + darkroom loupe
  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const reveals = Array.from(
      root.querySelectorAll<HTMLElement>("[data-ac-reveal]")
    );
    const staggers = Array.from(
      root.querySelectorAll<HTMLElement>("[data-ac-stagger]")
    );

    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) {
      reveals.forEach((el) => (el.dataset.acReveal = "in"));
      staggers.forEach((el) => (el.dataset.acStagger = "in"));
      return;
    }

    const revealIo = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          const el = entry.target as HTMLElement;
          el.dataset.acReveal = entry.isIntersecting ? "in" : "out";
        });
      },
      { rootMargin: "-6% 0px -8% 0px", threshold: 0.05 }
    );
    reveals.forEach((el) => revealIo.observe(el));

    const staggerIo = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const el = entry.target as HTMLElement;
            el.dataset.acStagger = "in";
            staggerIo.unobserve(el);
          }
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.12 }
    );
    staggers.forEach((el) => staggerIo.observe(el));

    const onPointerMove = (e: PointerEvent) => {
      const target = (e.target as HTMLElement | null)?.closest<HTMLElement>(
        ".ac-loupe"
      );
      if (!target) return;
      const rect = target.getBoundingClientRect();
      target.style.setProperty("--loupe-x", `${e.clientX - rect.left}px`);
      target.style.setProperty("--loupe-y", `${e.clientY - rect.top}px`);
    };
    root.addEventListener("pointermove", onPointerMove, { passive: true });

    // Scroll-scrubbed letter build / deconstruct animation on major headings
    let scrollRaf = 0;
    const kineticHeadings = Array.from(
      root.querySelectorAll<HTMLElement>(
        ".bio-introduction h2, .skills-heading h2, .projects-header h2, .experience-heading h2, .contact-opening h2"
      )
    );

    type CharMeta = {
      el: HTMLSpanElement;
      dx: number;
      dy: number;
      rot: number;
      stagger: number;
    };

    const headingChars: Array<{ heading: HTMLElement; chars: CharMeta[] }> = [];

    kineticHeadings.forEach((h) => {
      if (h.dataset.acSplit !== "1") {
        h.dataset.acSplit = "1";
        const fullText = h.textContent?.trim() ?? "";
        if (fullText && !h.getAttribute("aria-label")) {
          h.setAttribute("aria-label", fullText);
        }
        const walker = document.createTreeWalker(h, NodeFilter.SHOW_TEXT);
        const textNodes: Text[] = [];
        let n = walker.nextNode();
        while (n) {
          if (n.nodeValue && n.nodeValue.length > 0) textNodes.push(n as Text);
          n = walker.nextNode();
        }
        textNodes.forEach((tn) => {
          const frag = document.createDocumentFragment();
          const str = tn.nodeValue ?? "";
          for (let i = 0; i < str.length; i++) {
            const ch = str[i];
            if (ch === " " || ch === "\n" || ch === "\t") {
              frag.appendChild(document.createTextNode(ch));
            } else {
              const span = document.createElement("span");
              span.className = "ac-build-char";
              span.setAttribute("aria-hidden", "true");
              span.textContent = ch;
              frag.appendChild(span);
            }
          }
          tn.parentNode?.replaceChild(frag, tn);
        });
      }

      const spans = Array.from(h.querySelectorAll<HTMLSpanElement>(".ac-build-char"));
      const total = Math.max(1, spans.length - 1);
      const chars: CharMeta[] = spans.map((el, idx) => ({
        el,
        dx: 0,
        dy: 44,
        rot: 0,
        stagger: (idx / total) * 0.55,
      }));
      headingChars.push({ heading: h, chars });
    });

    const updateScrollFx = () => {
      scrollRaf = 0;
      const vh = window.innerHeight || 1;
      const topSweet = vh * 0.14;
      const botSweet = vh * 0.86;

      headingChars.forEach(({ heading, chars }) => {
        const rect = heading.getBoundingClientRect();
        const mid = rect.top + rect.height / 2;

        // 0 inside the sweet spot (fully built); ramps 0 -> 1 as it enters from bottom or breaks down leaving top
        let rawProgress = 0;
        let dirSign = 1;
        if (mid < topSweet) {
          rawProgress = Math.min(1, (topSweet - mid) / (vh * 0.28));
          dirSign = -1; // cascades cleanly upward out of view
        } else if (mid > botSweet) {
          rawProgress = Math.min(1, (mid - botSweet) / (vh * 0.30));
          dirSign = 1; // cascades cleanly upward into place
        }

        for (let i = 0; i < chars.length; i++) {
          const c = chars[i];
          const span = Math.max(0.25, 1 - c.stagger);
          const local = Math.max(0, Math.min(1, (rawProgress - c.stagger * 0.65) / span));
          // Crisp cubic ease-out
          const eased = 1 - Math.pow(1 - local, 3);
          if (eased < 0.002) {
            c.el.style.transform = "";
            c.el.style.opacity = "";
          } else {
            const ty = (c.dy * eased * dirSign).toFixed(1);
            const scale = (1 - eased * 0.08).toFixed(3);
            const opacity = Math.max(0, 1 - eased).toFixed(3);
            c.el.style.transform = `translate3d(0, ${ty}px, 0) scale(${scale})`;
            c.el.style.opacity = opacity;
          }
        }
      });
    };
    const onScroll = () => {
      if (!scrollRaf) scrollRaf = requestAnimationFrame(updateScrollFx);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    updateScrollFx();

    // Interactive 3D tilt on capability cards & project folders + magnetic buttons
    const tiltEls = Array.from(
      root.querySelectorAll<HTMLElement>(".skills-specimen, .project-folder")
    );
    const cleanups: Array<() => void> = [];

    tiltEls.forEach((el) => {
      el.classList.add("ac-tilt");
      const onMove = (e: PointerEvent) => {
        const r = el.getBoundingClientRect();
        const nx = (e.clientX - r.left) / r.width - 0.5;
        const ny = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = `perspective(900px) rotateX(${(-ny * 8).toFixed(2)}deg) rotateY(${(nx * 10).toFixed(2)}deg) translateY(-4px)`;
      };
      const onLeave = () => {
        el.style.transform = "";
      };
      el.addEventListener("pointermove", onMove);
      el.addEventListener("pointerleave", onLeave);
      cleanups.push(() => {
        el.removeEventListener("pointermove", onMove);
        el.removeEventListener("pointerleave", onLeave);
      });
    });

    const magEls = Array.from(
      root.querySelectorAll<HTMLElement>(".bio-projects, .draft-button")
    );
    magEls.forEach((el) => {
      const onMove = (e: PointerEvent) => {
        const r = el.getBoundingClientRect();
        const dx = (e.clientX - (r.left + r.width / 2)) * 0.22;
        const dy = (e.clientY - (r.top + r.height / 2)) * 0.22;
        el.style.transform = `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0)`;
      };
      const onLeave = () => {
        el.style.transform = "";
      };
      el.addEventListener("pointermove", onMove);
      el.addEventListener("pointerleave", onLeave);
      cleanups.push(() => {
        el.removeEventListener("pointermove", onMove);
        el.removeEventListener("pointerleave", onLeave);
      });
    });

    return () => {
      revealIo.disconnect();
      staggerIo.disconnect();
      root.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      if (scrollRaf) cancelAnimationFrame(scrollRaf);
      cleanups.forEach((fn) => fn());
    };
  }, []);

  // GA4 funnel: track each major chapter once when it enters the viewport
  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const sectionIds = ["biography", "experience", "projects", "skills", "contact"];
    const sections = sectionIds
      .map((id) => root.querySelector<HTMLElement>(`#${id}`))
      .filter((el): el is HTMLElement => el !== null);

    if (sections.length === 0) return;

    const seen = new Set<string>();
    const sectionIo = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const id = (entry.target as HTMLElement).id;
          if (!id || seen.has(id)) return;
          seen.add(id);
          trackEvent("section_view", { section_id: id });
          sectionIo.unobserve(entry.target);
        });
      },
      { threshold: 0.25 }
    );

    sections.forEach((el) => sectionIo.observe(el));
    return () => sectionIo.disconnect();
  }, []);

  return (
    <div ref={rootRef} className="portfolio">
      <Preloader />
      <ScrollRuler />
      <Script
        src="/scrollcraft/scrollcraft.js"
        strategy="afterInteractive"
        onReady={() => setScriptReady(true)}
      />
      {children}
    </div>
  );
}
