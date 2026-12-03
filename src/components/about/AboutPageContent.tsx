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
  { key: "antigravity", name: "Antigravity", note: "AI & Development" },
  { key: "gemini", name: "Google Gemini", note: "AI & Development" },
  { key: "ga4", name: "Google Analytics 4", note: "Marketing & Analytics" },
  { key: "meta-ads", name: "Meta Ads Manager", note: "Marketing & Analytics" },
  { key: "google-ads", name: "Google Ads", note: "Marketing & Analytics" },
];

const TOOLS_ROW_2: ToolItem[] = [
  { key: "notion", name: "Notion", note: "Productivity & Building" },
  { key: "canva", name: "Canva", note: "Design & Content" },
  { key: "ms-office", name: "MS Office", note: "Productivity & Building" },
  {
    key: "app-store-connect",
    name: "App Store Connect",
    note: "iOS App Publishing",
  },
  {
    key: "play-console",
    name: "Google Play Console",
    note: "Android App Publishing",
  },
  { key: "vercel", name: "Vercel", note: "Web Deployment" },
  { key: "netlify", name: "Netlify", note: "Web Deployment" },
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
              A founder turned growth marketer. I find what people need, build
              it, and learn from what happens next.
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
              I&apos;m Amr. I find what people need, then build it.
            </p>
            <div className="about-opening-copy">
              <p>
                I&apos;m a 27-year-old growth and marketing professional and
                founder based in Sheikh Zayed, Giza. I hold a Business
                Administration degree from Helwan University and an MBA in
                Marketing from the Arab Academy for Science, Technology &amp;
                Maritime Transport.
              </p>
              <p>
                My path wasn&apos;t a straight line. I started in retail sales,
                moved through customer service on international accounts, then
                built two ventures of my own. Each step taught me something
                different: how customers decide, how they complain, and what
                happens to an idea when it meets them.
              </p>
            </div>
          </div>

          <div
            className="about-story-shift about-story-shift--venture"
            data-about-reveal
          >
            <span className="about-story-index">02 / Ventures</span>
            <div className="about-shift-heading">
              I registered Anovera to build my own ventures.
            </div>
            <div className="about-shift-copy">
              <p>
                Two came out of it, and both taught me more than any job.
              </p>

              <div className="about-venture-block">
                <h3 className="about-venture-title">
                  <a
                    href="https://betychef.com/"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="about-story-link"
                  >
                    BetyChef<span>↗</span>
                  </a>
                  <span className="about-venture-sub">
                    A marketplace for homemade food
                  </span>
                </h3>
                <p>
                  Home chefs in Egypt run real businesses through WhatsApp and
                  blurry photos. They barely have an order system, no delivery
                  and no trusted place for customers to find them. BetyChef gave
                  them one app: a profile, a menu, order management and
                  payments, with delivery to be handled by a partner. Customers
                  could discover chefs, see dishes and order in one place. The
                  platform earned a commission: 10% on orders under 1,000 EGP
                  and 15% above.
                </p>
                <p>
                  It began when my mom struggled to find a cook for my
                  sister&apos;s wedding. I spoke to 180+ chefs, built the
                  operations guide, and shipped the customer app and chef
                  dashboard to the App Store and Google Play myself. The soft
                  launch brought ~100 downloads, 10 chefs and 8 real orders
                  worth 2,865 EGP, and the 10% commission earned 287 EGP — the
                  model worked as designed. Delivery was what ultimately held it
                  back. I signed a payment partnership with Paymob and built our
                  side of the Runners Co. delivery integration, but neither
                  partner went live — and rather than keep pushing alone against
                  an infrastructure problem I couldn&apos;t solve at that scale,
                  I chose to stop.
                </p>
              </div>

              <div className="about-venture-block">
                <h3 className="about-venture-title">
                  <a
                    href="https://egy-v-sable.vercel.app/booking"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="about-story-link"
                  >
                    Egy-V<span>↗</span>
                  </a>
                  <span className="about-venture-sub">
                    A digital gateway to Egypt&apos;s heritage
                  </span>
                </h3>
                <p>
                  It was sparked by a visit to the Gayer-Anderson Museum.
                  I&apos;d searched online beforehand and found almost nothing,
                  only to walk into a hidden gem — and if an Egyptian struggled
                  to find it, a tourist had no chance. What began as a college
                  catalog of heritage sites sat on the shelf until the business
                  model clicked: selling the tickets.
                </p>
                <p>
                  I built it around fast-track tickets at official prices with a
                  5–10% service fee, personalised itineraries, verified
                  multilingual stories, and a B2B offer for travel agencies,
                  hotels, and schools. I positioned it in the gap between the
                  two existing competitor platforms — Experience Egypt (which
                  inspires without booking) and Egypt Monuments (which sells
                  tickets without guiding the visit), both owned by e-Finance
                  and its subsidiary Eswaq. I wrote the business plan, left
                  Concentrix, registered Anovera, hired a dev team, and had a
                  working platform covering 30+ sites within a month.
                </p>
                <p>
                  Because my own plan flagged government ticket access as the
                  make-or-break risk, I tested it first by calling e-Finance —
                  and learned the state was already digitising ticket sales. I
                  walked away and carried those lessons straight into BetyChef.
                </p>
              </div>

              <p className="about-venture-takeaway">
                Neither venture scaled, but both left me with habits I still
                rely on: validate before you build, read a partner&apos;s real
                priorities, and know when to walk away.
              </p>
            </div>
          </div>

          <div
            className="about-story-shift about-story-shift--current"
            data-about-reveal
          >
            <span className="about-story-index">03 / Today</span>
            <div className="about-shift-heading">
              Today, I&apos;m building growth at{" "}
              <Link href="/projects" className="about-story-link">
                DAZU<span>↗</span>
              </Link>
              .
            </div>
            <div className="about-shift-copy">
              <p>
                At <strong>DAZU (Bright Creations)</strong> I run marketing
                across DAZU Wealth, Business and Realty. I mapped the channels
                and, with our agency Media Republic, took us from plan to a live
                Facebook and Instagram launch in six weeks. We&apos;ve converted
                ~10 early customers so far, and I&apos;m building the email
                flows that come next.
              </p>
            </div>
          </div>

          <div className="about-story-interlude" data-about-reveal>
            <span className="about-story-index">04 / How I build</span>
            <p className="about-interlude-statement">
              AI changed <span>what one person can ship.</span>
            </p>
            <div className="about-interlude-copy">
              <p>
                When my developer left BetyChef unfinished, I learned Claude
                Code and shipped the app myself. That was the beginning. I now
                use AI across my work: building and prototyping products,
                designing and shipping this website, automating repetitive
                tasks, and shipping side builds — including{" "}
                <strong>Mr.Fin</strong> (a personal finance bot to track my
                expenses), <strong>Ricoochet</strong> (an online game on the app
                stores), and <strong>Coach Gim</strong> (a gym trainer bot). I
                decide what to build and why, and AI helps me get there faster.
                Tools I use include Claude Code, Antigravity, Lovable, Google AI
                Studio, Notion and Gamma.
              </p>
            </div>
          </div>

          <div
            className="about-story-shift about-story-shift--thinking"
            data-about-reveal
          >
            <span className="about-story-index">05 / How I see it</span>
            <div className="about-thinking-statement">
              I don&apos;t have one discipline.
              <br />
              <span>I have a habit.</span>
            </div>
            <div className="about-shift-copy">
              <p>
                Get close to the customer, find what&apos;s really blocking
                them, and build the smallest thing that tests it. It worked when
                180 chefs told me delivery was the problem, not features. It
                broke down when I tried to solve that alone. I learned from
                both.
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
                Turning an opportunity into a testable business. I&apos;ve
                validated demand, modeled revenue, registered a company, and
                negotiated partnerships and a merger.
              </p>
              <ul className="about-capability-skills">
                <li>Venture creation</li>
                <li>Business models</li>
                <li>Market research</li>
                <li>Partnerships</li>
                <li>Commercial planning</li>
              </ul>
            </div>
          </div>

          <div className="about-capability-row" data-about-reveal>
            <h2 className="about-capability-name">Growth &amp; Marketing</h2>
            <div className="about-capability-detail">
              <p>
                Planning and shipping the work that finds customers: segments,
                channel plans, launches, and the email flows that follow. At
                DAZU I took a launch from plan to live in six weeks.
              </p>
              <ul className="about-capability-skills">
                <li>Go-to-market</li>
                <li>Audience segmentation</li>
                <li>Brand positioning</li>
                <li>Meta Ads</li>
                <li>Email flows</li>
                <li>Analytics</li>
              </ul>
            </div>
          </div>

          <div className="about-capability-row" data-about-reveal>
            <h2 className="about-capability-name">Product &amp; Technology</h2>
            <div className="about-capability-detail">
              <p>
                Turning what customers need into something that works. I&apos;ve
                scoped the MVP, designed the flows, and built and shipped a
                mobile app with AI tools.
              </p>
              <ul className="about-capability-skills">
                <li>Product thinking</li>
                <li>UX &amp; customer journeys</li>
                <li>AI-assisted development</li>
                <li>Rapid prototyping</li>
                <li>App Store &amp; Google Play releases</li>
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
            <div className="about-closing-left">
              <span className="about-eyebrow">A work in progress</span>
              <h2>Still building.</h2>
              <p>
                I keep my work here in one place: what I&apos;ve built, what
                I&apos;m building now, and what I&apos;m learning from both.
              </p>
            </div>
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
      </section>
    </article>
  );
}
