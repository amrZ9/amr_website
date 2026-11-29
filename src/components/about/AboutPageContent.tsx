import React from "react";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { ToolLogo, type ToolKey } from "./ToolLogos";

interface CapabilityGroup {
  index: string;
  title: string;
  description: string;
  areas: string[];
}

interface ToolItem {
  key: ToolKey;
  name: string;
  note: string;
}

interface ToolGroup {
  id: string;
  title: string;
  tools: ToolItem[];
}

const CAPABILITIES: CapabilityGroup[] = [
  {
    index: "01",
    title: "Business & Venture Building",
    description:
      "Understanding business opportunities and turning them into viable ventures. My experience includes developing business concepts, evaluating markets, shaping business models, and taking ownership of the work required to establish and develop a business.",
    areas: [
      "Venture creation",
      "Business development",
      "Business models",
      "Market research",
      "Commercial planning",
    ],
  },
  {
    index: "02",
    title: "Growth & Marketing",
    description:
      "Developing the strategies and activities that help businesses position their products, reach the right audiences, and grow. My work covers both strategic planning and execution, from positioning and go-to-market strategies to customer acquisition, activation, and performance measurement.",
    areas: [
      "Growth strategy",
      "Go-to-market planning",
      "Brand positioning",
      "Marketing strategy",
      "Customer acquisition",
      "Marketing analytics",
    ],
  },
  {
    index: "03",
    title: "Product & Technology",
    description:
      "Working across the business and product sides to turn ideas into usable solutions. This includes shaping product concepts, thinking through user experiences, planning features, and using AI and modern development tools to prototype and build products.",
    areas: [
      "Product thinking",
      "Product development",
      "UX and customer journeys",
      "AI-assisted development",
      "Rapid prototyping",
    ],
  },
];

const TOOL_GROUPS: ToolGroup[] = [
  {
    id: "ai-development",
    title: "AI & Development",
    tools: [
      { key: "chatgpt", name: "ChatGPT", note: "AI assistant & ideation" },
      { key: "claude", name: "Claude", note: "AI reasoning & writing" },
      {
        key: "claude-code",
        name: "Claude Code",
        note: "AI-assisted development",
      },
      { key: "gemini", name: "Google Gemini", note: "Multimodal AI workflows" },
    ],
  },
  {
    id: "marketing-analytics",
    title: "Marketing & Analytics",
    tools: [
      {
        key: "ga4",
        name: "Google Analytics 4",
        note: "Web & product analytics",
      },
      {
        key: "meta-ads",
        name: "Meta Ads Manager",
        note: "Paid social campaigns",
      },
      {
        key: "google-ads",
        name: "Google Ads",
        note: "Search & performance ads",
      },
    ],
  },
  {
    id: "productivity-building",
    title: "Productivity & Building",
    tools: [
      { key: "notion", name: "Notion", note: "Docs, wikis & planning" },
      { key: "miro", name: "Miro", note: "Visual mapping & boards" },
      {
        key: "play-console",
        name: "Google Play Console",
        note: "Android app publishing",
      },
      { key: "vercel", name: "Vercel", note: "Web deployment & hosting" },
    ],
  },
];

export function AboutPageContent() {
  return (
    <article className="about-editorial">
      {/* ─── SECTION 01: INTRODUCTION ─── */}
      <section
        id="introduction"
        className="about-intro-section"
        aria-labelledby="about-heading"
      >
        <div className="wrap">
          <header className="about-opener" data-ac-reveal="out">
            <div className="about-eyebrow">
              <span>01 / About</span>
              <span className="about-eyebrow-sep" aria-hidden="true">
                ·
              </span>
              <span>Egypt</span>
            </div>
            <h1 id="about-heading" className="about-display-name">
              Amr Ahmed A. Aziz
            </h1>
            <p className="about-positioning">
              Business builder working across ventures, growth, marketing, and
              product development.
            </p>
          </header>

          <div className="about-intro-grid">
            {/* Sticky Editorial Rail */}
            <aside className="about-rail" aria-label="Profile overview">
              <figure className="about-portrait-frame">
                <img
                  src="/amr-portrait.jpg"
                  alt="Portrait of Amr Ahmed A. Aziz"
                  width={1280}
                  height={1280}
                  decoding="async"
                />
              </figure>

              <dl className="about-facts">
                <div className="about-fact-row">
                  <dt>Based in</dt>
                  <dd>Egypt</dd>
                </div>
                <div className="about-fact-row">
                  <dt>Current role</dt>
                  <dd>Growth &amp; Marketing, DAZU</dd>
                </div>
                <div className="about-fact-row">
                  <dt>Company</dt>
                  <dd>Anovera — BetyChef &amp; Egy-V</dd>
                </div>
                <div className="about-fact-row">
                  <dt>Education</dt>
                  <dd>MBA in Marketing · BBA, Helwan University</dd>
                </div>
              </dl>

              <div className="about-rail-links">
                <Link href="/cv" className="about-rail-link">
                  <span>View CV</span>
                  <ArrowUpRight size={15} aria-hidden="true" />
                </Link>
                <Link href="/projects" className="about-rail-link">
                  <span>Explore projects</span>
                  <ArrowUpRight size={15} aria-hidden="true" />
                </Link>
              </div>
            </aside>

            {/* Editorial Narrative */}
            <div className="about-narrative" data-ac-reveal="out">
              <p className="about-lead">
                I&apos;m Amr Ahmed A. Aziz, a business builder based in Egypt. I
                hold a bachelor&apos;s degree in Business Administration from
                Helwan University and an MBA in Marketing.
              </p>

              <p>
                My professional journey has taken me across sales, customer
                experience, entrepreneurship, marketing, growth, and product
                development. Working across these different areas has given me a
                practical understanding of how businesses operate, how customers
                think, and what it takes to take an idea from an initial concept
                to something people can actually use.
              </p>

              <p>
                Entrepreneurship has been a significant part of that journey.
                Through <strong>Anovera</strong>, the company I established, I
                founded two ventures: <strong>BetyChef</strong>, a marketplace
                connecting customers with homemade food providers, and{" "}
                <strong>Egy-V</strong>, an initiative focused on Egyptian
                heritage and experiences.
              </p>

              <p>
                Building these ventures meant taking responsibility for
                different aspects of the business, from identifying
                opportunities and shaping the business models to developing the
                products, thinking through customer experiences, and bringing
                the ideas to market. With BetyChef, I worked on building the
                marketplace and its digital product, eventually taking a
                hands-on role in rebuilding its application through AI-assisted
                development. With Egy-V, I explored a different business
                opportunity centered around making Egyptian heritage and
                experiences more accessible.
              </p>

              <p>
                Before moving into entrepreneurship and growth, I gained
                experience in sales and customer experience through roles at{" "}
                <strong>Egypt Laptop, Concentrix, and Alorica</strong>. These
                experiences exposed me to different business environments,
                customer expectations, and the commercial side of working with
                people and businesses.
              </p>

              <p>
                Currently, I work in Growth and Marketing at{" "}
                <strong>DAZU</strong>, contributing across its different
                business lines. My responsibilities span marketing strategy,
                brand positioning, go-to-market planning, product communication,
                and growth initiatives. The role brings together several areas
                of my experience, particularly understanding a business,
                positioning its products, and developing ways to reach and grow
                its market.
              </p>

              <p>
                Technology and AI have become increasingly important to how I
                approach building. I&apos;m particularly interested in how these
                technologies are changing the way products are developed and
                what individuals and small teams can accomplish with them. I
                actively experiment with AI-assisted development, automation,
                and emerging tools, applying them to real products and
                workflows. Rebuilding BetyChef&apos;s application is one example
                of how I&apos;ve used AI to take a more direct role in product
                development, moving from defining what a product should do to
                actively working on how it gets built.
              </p>

              <div className="about-narrative-closing">
                <p>
                  I don&apos;t see myself as belonging to one particular
                  discipline. My interests and experience span business,
                  marketing, technology, and product development. What connects
                  most of them, however, is building.
                </p>

                <p>
                  I approach problems by understanding what needs to be done,
                  figuring out what resources and knowledge are required, and
                  bringing the different pieces together. Whether it&apos;s
                  starting a business, developing a product, or working on a
                  growth initiative, I&apos;m interested in moving from an idea
                  to something tangible.
                </p>

                <p>
                  These experiences have shaped my capabilities across business
                  building, growth, marketing, and product development. They
                  reflect how I work: combining business understanding with
                  practical execution and moving between disciplines when
                  that&apos;s what it takes to get something done.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ─── SECTION 02: SKILLS & CAPABILITIES ─── */}
      <section
        id="capabilities"
        className="about-section-block"
        aria-labelledby="capabilities-heading"
      >
        <div className="wrap">
          <div className="about-section-header" data-ac-reveal="out">
            <span className="about-eyebrow">02 / Skills &amp; Capabilities</span>
            <div className="about-section-title-row">
              <h2 id="capabilities-heading">Skills &amp; Capabilities</h2>
              <p className="about-section-intro">
                My experience brings together three areas that often overlap in
                the work I do.
              </p>
            </div>
          </div>

          <div className="about-capabilities-list">
            {CAPABILITIES.map((cap, idx) => (
              <div
                key={cap.index}
                className="about-capability-row"
                data-ac-stagger="out"
                style={{ ["--ac-delay" as string]: `${idx * 80}ms` }}
              >
                <div className="about-capability-meta">
                  <span className="about-capability-index" aria-hidden="true">
                    {cap.index}
                  </span>
                  <h3>{cap.title}</h3>
                </div>

                <div className="about-capability-body">
                  <p>{cap.description}</p>
                  <div className="about-capability-areas">
                    <span className="about-areas-label">
                      Areas of experience
                    </span>
                    <ul className="about-area-tags" aria-label={`${cap.title} areas of experience`}>
                      {cap.areas.map((area) => (
                        <li key={area}>{area}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ─── SECTION 03: TOOLS & TECHNOLOGIES ─── */}
      <section
        id="tools"
        className="about-section-block about-tools-section"
        aria-labelledby="tools-heading"
      >
        <div className="wrap">
          <div className="about-section-header" data-ac-reveal="out">
            <span className="about-eyebrow">03 / Tools &amp; Technologies</span>
            <div className="about-section-title-row">
              <h2 id="tools-heading">Tools &amp; Technologies</h2>
              <p className="about-section-intro">
                A selection of tools I work with across AI, marketing,
                analytics, product development, and collaboration.
              </p>
            </div>
          </div>

          <div className="about-tools-groups">
            {TOOL_GROUPS.map((group, gIdx) => (
              <div
                key={group.id}
                className="about-tool-group"
                data-ac-stagger="out"
                style={{ ["--ac-delay" as string]: `${gIdx * 80}ms` }}
              >
                <h3 className="about-tool-group-title">{group.title}</h3>
                <ul className="about-tool-grid">
                  {group.tools.map((tool) => (
                    <li key={tool.key} className="about-tool-tile">
                      <span className="about-tool-icon-wrap">
                        <ToolLogo tool={tool.key} className="about-tool-svg" />
                      </span>
                      <span className="about-tool-text">
                        <span className="about-tool-name">{tool.name}</span>
                        <span className="about-tool-note">{tool.note}</span>
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </section>
    </article>
  );
}
