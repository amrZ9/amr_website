export interface ExperienceStat {
  value: string;
  label: string;
}

export interface ExperienceSubSection {
  title: string;
  tag?: string;
  paragraphs: string[];
}

export interface ExperienceItem {
  id: string;
  variant: string;
  badge?: string;
  badgeVariant?: "current" | "venture" | "work" | "extracurricular" | "internship";
  date: string;
  title: string;
  place: string;
  location?: string;
  description: string;
  story?: string[];
  sections?: ExperienceSubSection[];
  highlights?: string[];
  stats?: ExperienceStat[];
  links?: { label: string; href: string }[];
}

export interface SkillGroup {
  id: string;
  title: string;
  note: string;
  items: string[];
}

export interface CaseStudyFact {
  label: string;
  value: string;
}

export interface CaseStudyNarrativeSection {
  title: string;
  paragraphs?: string[];
  bullets?: string[];
  steps?: string[];
}

export interface ArchitectureNode {
  label: string;
  sublabel?: string;
}

export interface ProjectItem {
  id: string;
  accent?: string;
  kind: "case-study" | "showcase";
  title: string;
  subtitle: string;
  folderLabel: string;
  folderAction: string;
  category: string;
  summary: string;
  image?: string;
  imageAlt?: string;
  stack?: string[];
  highlights?: string[];
  links?: { label: string; href: string }[];
  facts?: CaseStudyFact[];
  privacyNote?: string;
  narrative?: CaseStudyNarrativeSection[];
  architecture?: {
    title: string;
    nodes: ArchitectureNode[];
    note?: string;
  };
}

export interface EducationItem {
  id: string;
  badge?: string;
  date: string;
  degree: string;
  institution: string;
  location?: string;
  description: string;
  highlights?: string[];
}

export interface ProfileData {
  meta: {
    title: string;
    description: string;
  };
  shortName: string;
  fullName: string;
  rolePrimary: string;
  roleSecondary: string;
  heroTitleLines: [string, string];
  heroYear: string;
  heroFocusTag: string;
  portraitImage: string;
  portraitAlt: string;
  currentRole: {
    label: string;
    company: string;
    title: string;
    location: string;
  };
  bioLead: {
    prefix: string;
    highlight1: string;
    middle: string;
    highlight2: string;
    suffix: string;
  };
  email: string;
  phone?: string;
  location?: string;
  githubUrl?: string;
  socials: {
    name: "LinkedIn" | "GitHub" | "Instagram" | "Upwork";
    href: string;
  }[];
  skillsHeading: string;
  skillsSubheading: string;
  skills: SkillGroup[];
  projectsIntro: string;
  projects: ProjectItem[];
  educationHeading: string;
  educationSubheading: string;
  education: EducationItem[];
  experienceHeading: string;
  experienceSubheading: string;
  experience: ExperienceItem[];
  contactHeading: string;
  contactSubheading: string;
  footer: {
    copyrightYear: string;
    finaleHeading: string;
    crowdName: string;
    crowdCaption: string;
    crowdDescription: string;
  };
}

export const profile: ProfileData = {
  meta: {
    title: "Amr Ahmed | Growth & Marketing Strategist · Founder",
    description:
      "Biography and CV of Amr Ahmed A.Aziz — Growth and marketing professional, MBA holder, and founder driving strategy across DAZU, BetyChef, and Egy-V.",
  },
  shortName: "Amr",
  fullName: "Amr Ahmed A.Aziz",
  rolePrimary: "Growth & Marketing Strategist",
  roleSecondary: "· Founder.",
  heroTitleLines: ["GROWTH", "STRATEGIST"],
  heroYear: "©2026",
  heroFocusTag: "/GROWTH · PRODUCT · FOUNDER",
  portraitImage: "/amr-portrait.webp",
  portraitAlt: "Black and white studio portrait of Amr Ahmed A.Aziz",
  currentRole: {
    label: "Currently at",
    company: "DAZU (Bright Creations)",
    title: "Growth & Marketing",
    location: "Sheikh Zayed City, Giza, Egypt",
  },
  bioLead: {
    prefix: "MBA holder with a ",
    highlight1: "founder's mindset",
    middle: " — understanding what people need and ",
    highlight2: "building something they'll actually use",
    suffix: ".",
  },
  email: "amrz08875@gmail.com",
  phone: "+20 (0) 155 126 9903",
  location: "Sheikh Zayed City, Giza, Egypt",
  socials: [
    {
      name: "LinkedIn",
      href: "https://www.linkedin.com/in/amr-z9/",
    },
    {
      name: "GitHub",
      href: "https://github.com/Amrz9",
    },
  ],
  skillsHeading: "Capabilities",
  skillsSubheading: "Strategy, execution,\nand the tools behind it.",
  skills: [
    {
      id: "skills-core",
      title: "Core Skills",
      note: "Go-to-Market, Brand Direction & Cross-Functional Leadership",
      items: [
        "Go-to-market planning",
        "Stakeholder negotiation",
        "Brand & UX direction",
        "Customer segmentation & targeting",
        "Team leadership",
        "Customer-facing communication",
      ],
    },
    {
      id: "skills-tools",
      title: "Tools & Platforms",
      note: "AI-Assisted Building, Analytics, Design & Travel GDS",
      items: [
        "Claude Code",
        "Lovable",
        "Notion",
        "Google Analytics",
        "Canva",
        "Gamma",
        "Amadeus / Farelogix (GDS)",
        "MS Office",
      ],
    },
  ],
  projectsIntro:
    "Products, apps, and tools I built end-to-end with AI — from a two-sided food marketplace to native mobile and desktop apps. Open a folder to explore.",
  projects: [
    {
      id: "betychef-ai",
      kind: "showcase",
      title: "BetyChef",
      subtitle: "Homemade food marketplace (iOS, Android & Chef Dashboard)",
      folderLabel: "Marketplace app",
      folderAction: "Open folder",
      category: "Mobile & Web · Claude Code",
      summary:
        "A two-sided homemade food marketplace connecting home chefs with customers in Egypt. After the original build stalled, I took over with Claude Code and shipped both the customer app and the chef dashboard to the Apple App Store and Google Play.",
      stack: ["Claude Code", "iOS & Android", "Chef Dashboard", "Paymob", "Runners Co. API"],
      highlights: [
        "Interviewed 180+ home chefs to validate demand and uncover delivery as the core bottleneck.",
        "Shipped both the customer app and chef dashboard to the App Store and Google Play using Claude Code.",
        "Proved the end-to-end order, fulfillment, and 10% commission loop with 10 active chefs before making the disciplined call to stop.",
      ],
      links: [{ label: "betychef.com", href: "https://betychef.com" }],
    },
    {
      id: "ricochet",
      kind: "showcase",
      title: "RICOCHET",
      subtitle: "One-swipe momentum puzzle game",
      folderLabel: "Mobile game",
      folderAction: "Open folder",
      category: "Game · iOS & Android",
      summary:
        "A minimalist, hyper-tactile one-swipe momentum puzzle game spanning 100 obsidian-glass levels across 10 worlds — built end-to-end with AI and packaged natively for iOS and Android.",
      stack: ["React", "TypeScript", "Vite", "Tailwind CSS", "Capacitor (iOS & Android)", "Haptics", "Gemini"],
      highlights: [
        "Designed and built 100 handcrafted levels across 10 distinct worlds with tactile haptic feedback.",
        "Packaged as a native mobile app for both iOS and Android using Capacitor.",
        "Built a companion landing site and Firestore-backed rules alongside the game client.",
      ],
    },
    {
      id: "mr-trader",
      kind: "showcase",
      title: "Mr. Trader",
      subtitle: "Math-driven trading bot + AI advisor",
      folderLabel: "Automation bot",
      folderAction: "Open folder",
      category: "Trading Bot · Python + Gemini",
      summary:
        "An automated trading bot where 100% of buy and sell execution is driven by a deterministic mathematical engine — paired with Gemini AI running in non-blocking advisor mode for 6-hour check-ins, trade notes, and loss post-mortems.",
      stack: ["Python", "Deterministic Math Engine", "Gemini API", "Always-On Runner"],
      highlights: [
        "Pure-math execution engine matched 1:1 with a 30-day backtesting time-machine.",
        "Zero AI trade vetoes — Gemini runs strictly in advisor and reporting mode for 6-hour check-ins and post-mortems.",
        "Built with a dedicated keep-alive runner so it operates continuously without babysitting.",
      ],
    },
    {
      id: "screen-companion",
      kind: "showcase",
      title: "Screen Companion",
      subtitle: "Native macOS Swift utility app",
      folderLabel: "macOS app",
      folderAction: "Open folder",
      category: "Desktop App · Swift",
      summary:
        "A native macOS desktop companion app built from scratch in Swift and compiled into a standalone .app bundle to live quietly alongside daily work.",
      stack: ["Swift", "Swift Package Manager", "macOS Native"],
      highlights: [
        "Built and compiled as a native macOS application bundle (Screen Companion.app).",
        "Created with AI-assisted Swift development to solve a personal desktop workflow need.",
      ],
    },
    {
      id: "amr-website",
      kind: "showcase",
      title: "This Website",
      subtitle: "Interactive portfolio & CV platform",
      folderLabel: "Web build",
      folderAction: "Open folder",
      category: "Web App · Next.js 15",
      summary:
        "My personal website, career roadmap, CV viewer, and interactive neighborhood scene — designed, iterated, and shipped using AI coding workflows.",
      stack: ["Next.js 15", "React 19", "TypeScript", "Static Export", "Custom CSS"],
      highlights: [
        "Custom winding SVG career roadmap, interactive folder modals, and dedicated CV viewer.",
        "Light and dark theme atmosphere with responsive mobile-first layouts.",
      ],
    },
    {
      id: "boring-notch-custom",
      kind: "showcase",
      title: "Boring Notch (Custom)",
      subtitle: "Customized macOS Dynamic Island fork",
      folderLabel: "macOS fork",
      folderAction: "Open folder",
      category: "macOS App · Swift Fork",
      summary:
        "My personalized fork of Boring Notch — customized with AI-assisted Swift edits to tailor the MacBook notch experience to my own daily workflow.",
      stack: ["Swift", "SwiftUI", "macOS", "Open-Source Fork"],
      highlights: [
        "Forked and modified the native Swift codebase to fit my personal macOS setup.",
        "Built and compiled locally using AI-assisted debugging and customization.",
      ],
    },
    {
      id: "tendedero-custom",
      kind: "showcase",
      title: "Tendedero (Custom)",
      subtitle: "Customized macOS screenshot clothesline",
      folderLabel: "macOS fork",
      folderAction: "Open folder",
      category: "macOS App · Swift Fork",
      summary:
        "My customized build of Tendedero — a lightweight macOS menu-bar utility that hangs recent screenshots on a line under the menu bar for instant drag-and-drop, tweaked with AI to match how I work.",
      stack: ["Swift", "Swift Package Manager", "macOS", "Open-Source Fork"],
      highlights: [
        "Customized and compiled from source for macOS using Swift Package Manager.",
        "Streamlines my daily screenshot workflow across design, writing, and product reviews.",
      ],
    },
    {
      id: "mac-storage-monitor",
      kind: "showcase",
      title: "Macintosh HD Monitor",
      subtitle: "Always-on live storage dashboard",
      folderLabel: "Utility tool",
      folderAction: "Open folder",
      category: "Utility · Standalone HTML",
      summary:
        "A lightweight, single-file live storage monitor built to keep an eye on Macintosh HD disk usage without heavy third-party system cleaners.",
      stack: ["HTML", "CSS", "JavaScript"],
      highlights: [
        "Zero-dependency standalone dashboard that opens instantly in any browser.",
        "Built in one session to solve a real day-to-day Mac storage annoyance.",
      ],
    },
  ],
  educationHeading: "Education.",
  educationSubheading:
    "Academic foundations in business and marketing.\nWhere the frameworks behind the work started.",
  education: [
    {
      id: "aast-mba",
      badge: "Master's",
      date: "MBA",
      degree: "Master of Business Administration (MBA) — Marketing",
      institution:
        "Arab Academy for Science, Technology & Maritime Transport (AASTMT)",
      location: "Egypt",
      description:
        "Graduate focus on marketing strategy, consumer behavior, brand positioning, and commercial planning.",
    },
    {
      id: "helwan-bba",
      badge: "Bachelor's",
      date: "B.Sc.",
      degree: "Bachelor of Business Administration",
      institution: "Helwan University",
      location: "Cairo, Egypt",
      description:
        "Core grounding in business administration, management, and economics — alongside hands-on student ventures in Enactus and X-Project.",
    },
  ],
  experienceHeading: "Experience.",
  experienceSubheading: "What I built, led, and moved forward.\nFrom today back to the foundations.",
  experience: [
    {
      id: "dazu-role",
      variant: "journey-now",
      badge: "Current role",
      badgeVariant: "current",
      date: "Sep 2026 – Present",
      title: "Growth & Marketing",
      place: "DAZU (Bright Creations)",
      location: "Smart Village, Giza",
      description:
        "Building the marketing function from zero — audiences, channels, and a live launch.",
      story: [
        "I joined DAZU to build marketing from the ground up. Before touching acquisition, I identified our target audiences, defined user segments, mapped the channels worth showing up on, and helped sharpen the user experience across our website and app.",
        "Working alongside our agency, Media Republic, we took the brand from plan to a live Facebook and Instagram launch in six weeks.",
        "Since launch, we've already acquired ~10 early customers, and I'm now building out the email flows and next wave of growth campaigns.",
      ],
      highlights: [
        "Defined target audiences, user segments, and channel strategy from scratch — alongside UX improvements on the website and app.",
        "Coordinated with Media Republic to go from strategy to a live Facebook and Instagram launch in 6 weeks.",
        "Acquired ~10 early customers post-launch and built the email campaign foundation for the next growth phase.",
      ],
      stats: [
        { value: "6 wks", label: "Strategy to live launch" },
        { value: "3", label: "Business lines" },
      ],
    },
    {
      id: "alorica-role",
      variant: "journey-masters",
      badge: "Part-Time",
      badgeVariant: "work",
      date: "May 2026 – Sep 2026",
      title: "Customer Service Agent",
      place: "Alorica",
      location: "QVC Account",
      description:
        "Balanced a part-time role on the QVC account alongside building BetyChef — delivering fast, accurate order support during live broadcasts.",
      story: [
        "On the QVC account, I handled inbound customer orders in real time while viewers watched live TV shows. It demanded speed, accuracy, and a calm, reassuring voice on every call so customers checked out smoothly.",
      ],
      highlights: [
        "Processed real-time customer orders under live-broadcast pace with high accuracy.",
        "Delivered clear, patient phone support while consistently meeting quality metrics.",
      ],
    },
    {
      id: "betychef-role",
      variant: "journey-freelance",
      badge: "Venture",
      badgeVariant: "venture",
      date: "Oct 2025 – Sep 2026",
      title: "Founder",
      place: "BetyChef",
      location: "Homemade Food Marketplace",
      description:
        "It started at my sister's wedding, when my mom couldn't find the right person to cook. I spent a year building the marketplace that should have existed, shipped it, and stopped it when the delivery problem outgrew me.",
      story: [
        "Home chefs in Egypt run real businesses through WhatsApp messages and blurry photos, with no delivery, no order system and no trusted place for customers to find them. I saw it first-hand when my mom struggled to find the right cook for my sister's wedding. I researched the market and found a few players. One had already closed over operational problems, so I chased down why. I approached the active ones about a partnership and got silence or a no, so I decided to build.",
        "While a freelance developer built the app, I built the demand side. I spoke to 180+ chefs, and the answer was clear: delivery mattered most, and everything else was a bonus. I wrote the marketing foundation and an operations guide, planned the chef-handler and chef-support roles, and put together a small team: a freelance designer and an onboarding specialist.",
        "The build slipped from one month to six. Meanwhile I explored a merger with Akla, a fast-growing competitor, bringing my execution plan and the operations I'd already built. It looked promising until we found we weren't the right match. Then my developer relationship broke down and I was left with no finished product. I picked up Claude Code, built the rest myself, and shipped to the App Store and Google Play: a customer app, and a chef dashboard for menus, dishes and orders.",
        "In the 2 to 3 months after soft launch, with chefs handling their own delivery, the app drew ~100 downloads, 10 active chefs and 8 real orders worth 2,865 EGP, a 358 EGP average. The 10% commission model worked in practice, earning 287 EGP. Small numbers, but the full loop worked: customers ordered, chefs accepted and cooked, orders were delivered, and the platform earned its cut.",
        "Delivery was still the bottleneck. I signed a contract with Paymob for online payments and agreed a partnership with Runners Co. for delivery. I built the Runners integration from my side and had it ready for their review and testing, but their team was mid-update on their own app and we never got to it. Neither integration went live. Building alone, I couldn't solve delivery at that scale, so I made the call to stop.",
      ],
      highlights: [
        "Interviewed 180+ home chefs to validate demand and uncovered delivery as the core bottleneck.",
        "Took over the stalled build using Claude Code and shipped both the customer app and chef dashboard to iOS and Android.",
        "Proved the end-to-end marketplace loop with 10 active chefs, 8 real orders (2,865 EGP GMV), and 287 EGP in commissions.",
        "Signed Paymob for payments and built the Runners Co. delivery integration before making the call to shut down when delivery couldn't scale solo.",
      ],
      stats: [
        { value: "180+", label: "Chefs interviewed" },
        { value: "2 apps", label: "Shipped (iOS & Android)" },
        { value: "10", label: "Active chefs" },
        { value: "Full loop", label: "Order-to-commission proven" },
      ],
    },
    {
      id: "egyv-role",
      variant: "journey-freelance",
      badge: "Venture",
      badgeVariant: "venture",
      date: "Jul 2025 – Oct 2025",
      title: "Founder",
      place: "Egy-V (Anovera)",
      location: "Heritage Ticketing",
      description:
        "It started with a museum I couldn't find online. I turned it into a full business plan, built the platform, and stopped when I couldn't mitigate the critical risk I'd anticipated.",
      story: [
        "Egy-V started at the Gayer-Anderson Museum — a place I searched online beforehand and found almost nothing about, only to walk into one of Egypt's hidden gems. One question kept bugging me: if I, as an Egyptian, struggle to find places like this, a tourist has no chance. I started it as a college project cataloging Egypt's heritage sites, but the business model was incomplete and had flaws, so I shelved it.",
        "Years later, on a day off, it clicked: what if I sell the entry tickets? The model came together around official ticket prices, personalized itineraries, verified multilingual stories, and a B2B layer for travel agencies, hotels, and schools (bulk tickets, group bookings, subscriptions). Positioned between Experience Egypt (which inspires but can't book) and Egypt Monuments (which sells tickets but doesn't guide the visit), I developed a full business plan covering market analysis, five traveler personas, five institutional segments, branding, a six-phase roadmap, and a risk register.",
        "Then I left Concentrix and hired a developer team. Within a month I had a working website and dashboard with 30+ heritage sites built out. Since selling tickets required a license, I registered my own company, Anovera, and got my tax ID.",
        "In my own risk register, I had ranked government ticketing access as the #1 critical risk — so I tested it early. When I reached out to e-Finance for API access and learned the state was already digitizing ticket sales directly, it became clear I couldn't mitigate that risk at my scale. I made the disciplined call to stop and carried everything I learned straight into BetyChef.",
      ],
      highlights: [
        "Authored a full investor-grade business plan covering market sizing, 16 audience segments, B2C/B2B revenue streams, a 6-phase roadmap, and risk mitigation.",
        "Took the idea from concept to a working website and dashboard with 30+ heritage sites in one month.",
        "Registered Anovera and established the legal and tax foundation required to operate.",
        "Validated the #1 critical risk directly with e-Finance and shut down early when it proved unmitigable.",
      ],
    },
    {
      id: "concentrix-role",
      variant: "journey-masters",
      badge: "Full-Time",
      badgeVariant: "work",
      date: "Mar 2024 – Jul 2025",
      title: "Customer Service Agent",
      place: "Concentrix",
      location: "Booking.com · HSBC · Expedia",
      description:
        "Joined straight after military service. Delivered high-empathy customer experience across three international accounts and CRM environments — de-escalating frustrated customers and solving complex travel and banking issues.",
      sections: [
        {
          title: "Booking.com",
          tag: "Phone · Global Hotel Reservations",
          paragraphs: [
            "My first time in a headset, supporting travelers worldwide with urgent hotel booking issues, cancellations, and property disputes. I focused on calming frustrated guests, taking ownership of their problems, and hitting my quality and CSAT targets consistently.",
          ],
        },
        {
          title: "HSBC",
          tag: "Banking · 3 Months of Training",
          paragraphs: [
            "Completed three months of intensive banking, compliance, and verification training before proactively transferring to Expedia for a higher-velocity problem-solving environment.",
          ],
        },
        {
          title: "Expedia",
          tag: "Travel & Flights · 6 Months",
          paragraphs: [
            "The steepest learning curve — handling high-stress flight disruptions, rebookings, and angry travelers in real time. Mastered GDS platforms (Amadeus, Farelogix), fare rules, and multi-CRM workflows from scratch to resolve complex itineraries cleanly before leaving to build Egy-V.",
          ],
        },
      ],
    },
    {
      id: "carrefour-role",
      variant: "journey-internship",
      badge: "Internship",
      badgeVariant: "internship",
      date: "Feb 2022",
      title: "Operations Intern",
      place: "Carrefour (Majid Al Futtaim)",
      location: "Cashier Operations",
      description:
        "A two-week internship in Carrefour's first intern wave. I learned how a cashier cycle runs and got a first look at how hypermarkets operate, plus sessions on personal branding and marketing. It ended with a case study on what we'd add to Majid Al Futtaim.",
    },
    {
      id: "enactus-role",
      variant: "journey-bachelors",
      badge: "Extracurricular",
      badgeVariant: "extracurricular",
      date: "Apr 2021 – Sep 2022",
      title: "Enactus Helwan University",
      place: "Sustainability Ventures",
      description:
        "Two roles across two student sustainability ventures — raising sponsorships and retail partners for Bamboo, then building the MVP supply chain for PLASEA.",
      sections: [
        {
          title: "Project Member",
          tag: "PLASEA · Seaweed-based biodegradable bags",
          paragraphs: [
            "As a Project Member on PLASEA, I helped build a venture turning seaweed waste into biodegradable plastic bags from the ground up — sourcing the initial supplies for the MVP and researching the production process before scaling.",
          ],
        },
        {
          title: "Fundraiser",
          tag: "Bamboo · Reducing plastic waste",
          paragraphs: [
            "As a Fundraiser on Bamboo, I pitched sponsors and approached local cafés to adopt bamboo alternatives to single-use plastics — real-world outreach and selling for a real customer.",
          ],
        },
      ],
    },
    {
      id: "xproject-role",
      variant: "journey-internship",
      badge: "Extracurricular",
      badgeVariant: "extracurricular",
      date: "Nov 2020 – Aug 2021",
      title: "Project Manager",
      place: "X-Project",
      location: "Mal3ab · Team of 15",
      description:
        "I led a team of 15 to take Mal3ab, a football-field booking marketplace, from idea to a full business plan.",
      story: [
        "Mal3ab connects football fields with the players who want them: book a pitch whenever you want, and find places near you.",
        "As project manager I led a group of 15 through sessions on entrepreneurship, MVP definition, STP (segmentation, targeting, positioning) and business planning, and turned them into a complete business plan.",
        "We presented it at the final stage. We didn't win, and the project didn't continue.",
      ],
    },
    {
      id: "egypt-laptop-role",
      variant: "journey-bachelors",
      badge: "Sales",
      badgeVariant: "work",
      date: "May 2018 – Oct 2020",
      title: "Sales Assistant",
      place: "Egypt Laptop",
      location: "Al Bostan Mall · Genena Mall",
      description:
        "Retail hardware sales at Al Bostan Mall — ramped up fast to become a top branch performer specializing in high-ticket gaming laptops.",
      stats: [
        { value: "~800K", label: "EGP monthly target (branch ~5M)" },
        { value: "Q3 2018", label: "Employee of the Month" },
      ],
      story: [
        "Built deep product knowledge and consultative selling skills on the floor at Al Bostan Mall, matching customers with the right hardware and closing high-ticket gaming laptop sales as the category surged — earning the nickname \"Amr Gaming\" from my team.",
        "Named Employee of the Month within my first three months (Q3 2018), consistently carrying an ~800K EGP monthly individual target inside a ~5M EGP branch.",
        "Handpicked for the founding sales team launching the new Genena Mall branch in Nasr City before stepping away to focus on my university studies.",
      ],
      highlights: [
        "Earned Employee of the Month (Q3 2018) within the first 3 months on the sales floor.",
        "Carried an ~800K EGP monthly sales target (~15–20% of the ~5M EGP branch target), specializing in high-ticket gaming laptops.",
        "Selected for the founding sales team launching the new Genena Mall branch in Nasr City.",
      ],
    },
  ],
  contactHeading: "Let's talk.",
  contactSubheading:
    "Open to conversations about growth, product, and marketing — based in Sheikh Zayed City, Giza, Egypt.",
  footer: {
    copyrightYear: "2026",
    finaleHeading: "See you around.",
    crowdName: "AMR.",
    crowdCaption: "Understand what people need. Build what they'll use.",
    crowdDescription:
      "Illustrated street scene with portrait standing among passersby.",
  },
};
