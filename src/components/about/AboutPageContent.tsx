"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowDown, ArrowUpRight } from "lucide-react";
import { ToolLogo, type ToolKey } from "./ToolLogos";

interface ToolItem {
  key: ToolKey;
  name: string;
  note: string;
}

const TOOLS_ROW_1: ToolItem[] = [
  { key: "chatgpt", name: "ChatGPT", note: "AI & Development" },
  { key: "claude", name: "Claude", note: "AI & Development" },
  { key: "claude-code", name: "Claude Code", note: "AI & Development" },
  { key: "gemini", name: "Google Gemini", note: "AI & Development" },
  { key: "ga4", name: "Google Analytics 4", note: "Marketing & Analytics" },
  { key: "meta-ads", name: "Meta Ads Manager", note: "Marketing & Analytics" },
];

const TOOLS_ROW_2: ToolItem[] = [
  { key: "google-ads", name: "Google Ads", note: "Marketing & Analytics" },
  { key: "notion", name: "Notion", note: "Productivity & Building" },
  { key: "miro", name: "Miro", note: "Productivity & Building" },
  {
    key: "play-console",
    name: "Google Play Console",
    note: "Productivity & Building",
  },
  { key: "vercel", name: "Vercel", note: "Productivity & Building" },
];

export function AboutPageContent() {
  const rootRef = useRef<HTMLElement>(null);
  const progressRef = useRef<HTMLSpanElement>(null);
  const portraitRef = useRef<HTMLElement>(null);
  const [entered, setEntered] = useState(false);

  // 1. Smooth opening entrance
  useEffect(() => {
    const id = requestAnimationFrame(() => setEntered(true));
    return () => cancelAnimationFrame(id);
  }, []);

  // 2. Reading progress bar + reversible scroll reveals
  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;

    let rafId = 0;
    const updateProgress = () => {
      rafId = 0;
      if (!progressRef.current) return;
      const max = Math.max(
        1,
        document.documentElement.scrollHeight - window.innerHeight
      );
      const ratio = Math.max(0, Math.min(1, window.scrollY / max));
      progressRef.current.style.transform = `scaleX(${ratio})`;
    };

    const onScroll = () => {
      if (!rafId) rafId = requestAnimationFrame(updateProgress);
    };

    updateProgress();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });

    const reduceMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    const revealEls = Array.from(
      root.querySelectorAll<HTMLElement>("[data-about-reveal]")
    );

    if (reduceMotion || !("IntersectionObserver" in window)) {
      revealEls.forEach((el) => el.classList.add("is-visible"));
      return () => {
        cancelAnimationFrame(rafId);
        window.removeEventListener("scroll", onScroll);
        window.removeEventListener("resize", onScroll);
      };
    }

    root.classList.add("reveal-ready");
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          entry.target.classList.toggle("is-visible", entry.isIntersecting);
        });
      },
      { threshold: 0.06, rootMargin: "0px 0px -4% 0px" }
    );

    revealEls.forEach((el) => observer.observe(el));

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      observer.disconnect();
    };
  }, []);

  // 3. Subtle 3D tilt on portrait card (hover-capable pointers only)
  const handlePortraitMove = (e: React.MouseEvent<HTMLElement>) => {
    const el = portraitRef.current;
    if (!el || !window.matchMedia("(hover: hover)").matches) return;
    const r = el.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5;
    const y = (e.clientY - r.top) / r.height - 0.5;
    el.style.transform = `rotate(2deg) rotateX(${(-y * 8).toFixed(2)}deg) rotateY(${(x * 8).toFixed(2)}deg)`;
  };

  const handlePortraitLeave = () => {
    const el = portraitRef.current;
    if (el) el.style.transform = "rotate(2deg)";
  };

  return (
    <article
      ref={rootRef}
      className={`about-page${entered ? " is-entered" : ""}`}
    >
      {/* Top Reading Progress Hairline */}
      <div className="about-progress" aria-hidden="true">
        <span ref={progressRef} />
      </div>

      {/* ─── HERO ─── */}
      <section className="about-hero" aria-labelledby="about-heading">
        <div className="wrap about-hero-grid">
          <div className="about-hero-copy">
            <div
              className="about-hero-kicker about-enter-fade"
              style={{ ["--d" as string]: "40ms" }}
            >
              <span className="about-status-dot" aria-hidden="true" />
              <span className="about-eyebrow">About · Egypt</span>
            </div>

            <h1 id="about-heading" className="about-hero-title">
              <span className="about-word-mask">
                <span
                  className="about-word-inner"
                  style={{ ["--i" as string]: 0 }}
                >
                  Amr
                </span>
              </span>
              <span className="about-word-mask">
                <span
                  className="about-word-inner about-hero-outline"
                  style={{ ["--i" as string]: 1 }}
                >
                  Ahmed
                </span>
              </span>
              <span className="about-word-mask">
                <span
                  className="about-word-inner"
                  style={{ ["--i" as string]: 2 }}
                >
                  A.Aziz.
                </span>
              </span>
            </h1>

            <p
              className="about-hero-sub about-enter-fade"
              style={{ ["--d" as string]: "260ms" }}
            >
              My journey across business, entrepreneurship, marketing, and
              technology — and the curiosity that connects them.
            </p>

            <div
              className="about-hero-actions about-enter-fade"
              style={{ ["--d" as string]: "340ms" }}
            >
              <a className="about-cta" href="#story">
                <span>Get to know me</span>
                <span className="about-cta-icon" aria-hidden="true">
                  <ArrowDown size={14} />
                </span>
              </a>
              <Link className="about-secondary-link" href="/cv">
                <span>View &amp; get my CV</span>
                <ArrowUpRight size={15} aria-hidden="true" />
              </Link>
            </div>
          </div>

          <div
            className="about-hero-visual about-enter-fade"
            style={{ ["--d" as string]: "280ms" }}
            aria-label="Portrait"
          >
            <figure
              ref={portraitRef}
              className="about-portrait-card"
              onMouseMove={handlePortraitMove}
              onMouseLeave={handlePortraitLeave}
            >
              <img
                src="/amr-portrait.jpg"
                alt="Portrait of Amr Ahmed A. Aziz"
                width={1280}
                height={1280}
                decoding="async"
              />
            </figure>

            <div className="about-visual-seal" aria-hidden="true">
              <svg viewBox="0 0 100 100">
                <defs>
                  <path
                    id="aboutSealCircle"
                    d="M 50,50 m -36,0 a 36,36 0 1,1 72,0 a 36,36 0 1,1 -72,0"
                  />
                </defs>
                <text
                  fill="currentColor"
                  fontSize="7.4"
                  fontWeight="600"
                  letterSpacing="1.35"
                >
                  <textPath href="#aboutSealCircle">
                    CURIOUS BY NATURE · BUILDER BY CHOICE ·
                  </textPath>
                </text>
              </svg>
              <span className="about-visual-seal-dot" />
            </div>

            <div className="about-visual-caption">
              Based in Egypt · Always building
            </div>
          </div>
        </div>

        <div
          className="about-hero-scroll about-enter-fade"
          style={{ ["--d" as string]: "460ms" }}
          aria-hidden="true"
        >
          <i /> Scroll to explore <i />
        </div>
      </section>

      {/* ─── ONE CONTINUOUS EDITORIAL INTRODUCTION ─── */}
      <section className="about-story-section" id="story">
        <div className="wrap">
          <div className="about-story-opening" data-about-reveal>
            <span className="about-story-index">01 / A little about me</span>
            <p className="about-opening-line">
              I&apos;m Amr Ahmed A.Aziz — working across growth, marketing, and
              building products from Egypt.
            </p>
            <div className="about-opening-copy">
              <p>
                I hold a bachelor&apos;s degree in Business Administration from
                Helwan University and an MBA in Marketing from AAST.
              </p>
              <p>
                My professional journey has taken me across sales, customer
                experience, entrepreneurship, marketing, growth, and product
                development. Working across these different areas has given me a
                practical understanding of how businesses operate, how customers
                think, and what it takes to take an idea from an initial concept
                to something people can actually use.
              </p>
            </div>
          </div>

          <div
            className="about-story-shift about-story-shift--venture"
            data-about-reveal
          >
            <span className="about-story-index">02 / Ventures</span>
            <div className="about-shift-heading">
              I started Anovera to turn ideas into real ventures.
            </div>
            <div className="about-shift-copy">
              <p>
                Through <strong>Anovera</strong>, the company I established, I
                founded two ventures:{" "}
                <a
                  href="https://betychef.com/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="about-story-link"
                >
                  BetyChef<span>↗</span>
                </a>
                , a marketplace connecting customers with homemade food
                providers, and{" "}
                <a
                  href="https://egy-v-sable.vercel.app/booking"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="about-story-link"
                >
                  Egy-V<span>↗</span>
                </a>
                , an initiative focused on Egyptian heritage and experiences.
              </p>
              <p>
                Building these ventures meant taking responsibility for
                different aspects of the business, from identifying
                opportunities and shaping business models to developing
                products, thinking through customer experiences, and bringing
                ideas to market. With BetyChef, I worked on building the
                marketplace and its digital product, eventually taking a
                hands-on role in rebuilding its application through AI-assisted
                development. With Egy-V, I explored a different business
                opportunity centered around making Egyptian heritage and
                experiences more accessible.
              </p>
            </div>
          </div>

          <div
            className="about-story-shift about-story-shift--current"
            data-about-reveal
          >
            <span className="about-story-index">03 / Today</span>
            <div className="about-shift-heading">
              Today, I&apos;m working across growth, marketing, and business at{" "}
              <Link href="/projects" className="about-story-link">
                DAZU<span>↗</span>
              </Link>
              .
            </div>
            <div className="about-shift-copy">
              <p>
                My responsibilities span marketing strategy, brand positioning,
                go-to-market planning, product communication, and growth
                initiatives across its different business lines. The role brings
                together several areas of my experience: understanding a
                business, positioning its products, and developing ways to reach
                and grow its market.
              </p>
            </div>
          </div>

          <div className="about-story-interlude" data-about-reveal>
            <span className="about-story-index">04 / What keeps me curious</span>
            <p className="about-interlude-statement">
              Technology is changing <span>how things get built.</span>
            </p>
            <div className="about-interlude-copy">
              <p>
                I&apos;m particularly interested in what AI makes possible for
                individuals and small teams. I experiment with AI-assisted
                development, automation, and emerging tools, applying them to
                real products and workflows. Rebuilding BetyChef&apos;s
                application is one example of taking a more direct role in
                product development — moving from defining what a product should
                do to actively working on how it gets built.
              </p>
            </div>
          </div>

          <div
            className="about-story-shift about-story-shift--thinking"
            data-about-reveal
          >
            <span className="about-story-index">05 / How I see it</span>
            <div className="about-thinking-statement">
              I don&apos;t see myself belonging to one discipline.
              <br />
              <span>What connects most of what I do is building.</span>
            </div>
            <div className="about-shift-copy">
              <p>
                My interests and experience span business, marketing,
                technology, and product development. I approach problems by
                understanding what needs to be done, figuring out what resources
                and knowledge are required, and bringing the different pieces
                together.
              </p>
              <p>
                Whether it&apos;s starting a business, developing a product, or
                working on a growth initiative, I&apos;m interested in moving
                from an idea to something tangible. I like learning what I
                don&apos;t know, getting close to the problem, and moving
                between disciplines when that&apos;s what it takes to get
                something done.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* ─── CAPABILITIES — editorial rows, not cards ─── */}
      <section
        className="about-capabilities-section"
        id="capabilities"
        aria-label="Skills and capabilities"
      >
        <div className="wrap">
          <div className="about-capabilities-intro" data-about-reveal>
            <p>
              My experience brings together three areas that often overlap in
              the work I do.
            </p>
          </div>

          <div className="about-capability-row" data-about-reveal>
            <h2 className="about-capability-name">
              Business &amp; Venture Building
            </h2>
            <div className="about-capability-detail">
              <p>
                Understanding business opportunities and turning them into
                viable ventures. My experience includes developing business
                concepts, evaluating markets, shaping business models, and
                taking ownership of the work required to establish and develop a
                business.
              </p>
              <ul className="about-capability-skills">
                <li>Venture creation</li>
                <li>Business development</li>
                <li>Business models</li>
                <li>Market research</li>
                <li>Commercial planning</li>
              </ul>
            </div>
          </div>

          <div className="about-capability-row" data-about-reveal>
            <h2 className="about-capability-name">Growth &amp; Marketing</h2>
            <div className="about-capability-detail">
              <p>
                Developing the strategies and activities that help businesses
                position their products, reach the right audiences, and grow. My
                work covers both strategic planning and execution, from
                positioning and go-to-market strategies to customer acquisition,
                activation, and performance measurement.
              </p>
              <ul className="about-capability-skills">
                <li>Growth strategy</li>
                <li>Go-to-market planning</li>
                <li>Brand positioning</li>
                <li>Marketing strategy</li>
                <li>Customer acquisition</li>
                <li>Marketing analytics</li>
              </ul>
            </div>
          </div>

          <div className="about-capability-row" data-about-reveal>
            <h2 className="about-capability-name">Product &amp; Technology</h2>
            <div className="about-capability-detail">
              <p>
                Working across the business and product sides to turn ideas into
                usable solutions. This includes shaping product concepts,
                thinking through user experiences, planning features, and using
                AI and modern development tools to prototype and build products.
              </p>
              <ul className="about-capability-skills">
                <li>Product thinking</li>
                <li>Product development</li>
                <li>UX and customer journeys</li>
                <li>AI-assisted development</li>
                <li>Rapid prototyping</li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* ─── FULL-BLEED 2-ROW COUNTER-SCROLLING TOOLS MARQUEE ─── */}
      <section className="about-tools-section" id="tools">
        <div className="wrap">
          <div className="about-tools-lead" data-about-reveal>
            <span className="about-tools-line" aria-hidden="true" />
            <h2 className="about-tools-heading">The tools I use to build</h2>
            <span className="about-tools-line" aria-hidden="true" />
          </div>
        </div>

        <div
          className="about-tools-marquee-stack"
          role="region"
          aria-label="Tools and technologies marquee"
          data-about-reveal
        >
          <div className="about-tools-marquee">
            <div className="about-tools-marquee-track about-tools-marquee-track--left">
              {[0, 1].map((dup) => (
                <div
                  key={dup}
                  className="about-tools-marquee-group"
                  aria-hidden={dup === 1 || undefined}
                >
                  {[...TOOLS_ROW_1, ...TOOLS_ROW_1].map((tool, i) => (
                    <div
                      key={`${dup}-${i}-${tool.key}`}
                      className="about-tools-marquee-item"
                      title={`${tool.name} — ${tool.note}`}
                    >
                      <span className="about-tools-marquee-icon">
                        <ToolLogo tool={tool.key} className="about-tool-svg" />
                      </span>
                      <span className="about-tools-marquee-name">
                        {tool.name}
                      </span>
                      <span
                        className="about-tools-marquee-dot"
                        aria-hidden="true"
                      >
                        ✦
                      </span>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </div>

          <div className="about-tools-marquee about-tools-marquee--second">
            <div className="about-tools-marquee-track about-tools-marquee-track--right">
              {[0, 1].map((dup) => (
                <div
                  key={dup}
                  className="about-tools-marquee-group"
                  aria-hidden={dup === 1 || undefined}
                >
                  {[...TOOLS_ROW_2, ...TOOLS_ROW_2].map((tool, i) => (
                    <div
                      key={`${dup}-${i}-${tool.key}`}
                      className="about-tools-marquee-item"
                      title={`${tool.name} — ${tool.note}`}
                    >
                      <span className="about-tools-marquee-icon">
                        <ToolLogo tool={tool.key} className="about-tool-svg" />
                      </span>
                      <span className="about-tools-marquee-name">
                        {tool.name}
                      </span>
                      <span
                        className="about-tools-marquee-dot"
                        aria-hidden="true"
                      >
                        ✦
                      </span>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ─── CLOSING ─── */}
      <section className="about-closing">
        <div className="wrap">
          <div className="about-closing-inner" data-about-reveal>
            <div>
              <span className="about-eyebrow">A work in progress</span>
              <h2>
                Still building.
                <br />
                Still exploring.
              </h2>
            </div>
            <div className="about-closing-right">
              <p>
                I&apos;m always learning, testing ideas, and finding new ways to
                turn possibilities into something useful. This site is where I
                document some of that along the way.
              </p>
              <div className="about-closing-links">
                <Link className="about-cta" href="/cv">
                  <span>View &amp; get my CV</span>
                  <span className="about-cta-icon" aria-hidden="true">
                    <ArrowUpRight size={14} />
                  </span>
                </Link>
                <Link className="about-secondary-link" href="/projects">
                  <span>Explore projects</span>
                  <ArrowUpRight size={15} aria-hidden="true" />
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>
    </article>
  );
}
