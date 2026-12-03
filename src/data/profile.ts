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
  rolePrimary: "Growth & Marketing",
  roleSecondary: "& Founder.",
  heroTitleLines: ["GROWTH", "STRATEGIST"],
  heroYear: "©2026",
  heroFocusTag: "/GROWTH · PRODUCT · FOUNDER",
  portraitImage: "/amr-portrait.jpg",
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
    "Ventures founded, growth initiatives led, and early product builds. Open a folder to explore each story.",
  projects: [
    {
      id: "betychef",
      accent: "#f59e0b",
      kind: "case-study",
      title: "BetyChef",
      subtitle: "Homemade food marketplace",
      folderLabel: "Venture case study",
      folderAction: "Read case study",
      category: "BetyChef · Oct 2025 – Sep 2026",
      summary:
        "A homemade food delivery marketplace app connecting homemade food chefs directly with customers — validated with 100+ chef interviews, rebuilt using AI tools, and launched on the Apple App Store and Google Play.",
      facts: [
        { label: "Role", value: "Founder | Product & Growth Lead" },
        { label: "Platforms", value: "Apple App Store & Google Play" },
        { label: "Traction", value: "10 chefs · 59 pre-marketing downloads" },
        { label: "Partners", value: "Runners Co. · Paymob" },
      ],
      narrative: [
        {
          title: "Validation & Product Ownership",
          steps: [
            "Conducted 100+ direct conversations with homemade food chefs to confirm demand and define MVP scope before development began.",
            "Owned end-to-end product development, UX, vendor onboarding, customer segmentation, target market, and brand identity.",
            "Independently rebuilt and launched the app on the Apple App Store and Google Play using AI tools after development support fell through, driving real orders and collaborations.",
          ],
        },
        {
          title: "Growth & Operations",
          steps: [
            "Onboarded 10 chefs (supply-side) and reached 59 downloads (demand-side) pre-marketing to validate product-market fit before paid spend.",
            "Built a multi-channel launch content plan across Facebook, Instagram, and LinkedIn (12-post launch calendar).",
            "Outsourced delivery to Runners Co., signed a payment gateway partnership with Paymob, and hired a dedicated supply-side acquisition lead.",
          ],
        },
      ],
    },
    {
      id: "dazu-growth",
      accent: "#10b981",
      kind: "case-study",
      title: "DAZU Growth",
      subtitle: "Multi-line growth strategy",
      folderLabel: "Current role",
      folderAction: "Read overview",
      category: "DAZU (Bright Creations) · Sep 2026 – Present",
      summary:
        "Driving growth strategy, marketing operations, and campaign execution across DAZU's Wealth, Business, and Realty lines.",
      facts: [
        { label: "Role", value: "Growth & Marketing" },
        { label: "Company", value: "DAZU (Bright Creations)" },
        { label: "Lines", value: "Wealth · Business · Realty" },
        { label: "Agency", value: "Media Republic" },
      ],
      narrative: [
        {
          title: "Strategy & Execution",
          steps: [
            "Develop growth strategies and marketing initiatives across DAZU Wealth, Business, and Realty.",
            "Coordinate with Media Republic on brand direction, content planning, campaign execution, and marketing deliverables.",
            "Build growth programs and conversion initiatives to improve acquisition, activation, and customer engagement.",
            "Establish marketing operations, KPI tracking, budgets, and campaign calendars for measurable growth.",
          ],
        },
      ],
    },
    {
      id: "egy-v",
      accent: "#d97706",
      kind: "case-study",
      title: "Egy-V",
      subtitle: "Egypt heritage ticketing",
      folderLabel: "Venture case study",
      folderAction: "Read case study",
      category: "Egy-V · Jul 2025 – Oct 2025",
      summary:
        "A one-stop platform to discover Egypt's historical sites and book entry tickets online — like a digital gateway to Egypt's heritage.",
      facts: [
        { label: "Role", value: "Founder" },
        { label: "Entity", value: "Registered company (Anovera)" },
        { label: "Database", value: "30+ historical & cultural sites" },
        { label: "Outcome", value: "Disciplined shutdown on B2G blocker" },
      ],
      narrative: [
        {
          title: "Execution & Market Sizing",
          steps: [
            "Validated market demand and scoped an MVP through independent research, surveys, and site-level data collection.",
            "Registered Anovera and modeled revenue and cost forecasts to inform the business plan and go-to-market approach.",
            "Commissioned a freelance team to build the platform website and compiled a database of 30+ historical and cultural sites.",
          ],
        },
        {
          title: "Strategic Decision",
          paragraphs: [
            "Pursued a B2G partnership with eFinance for ticketing integration under the ministry's digitization initiative. When required government approvals did not materialize, concluded the B2G model wasn't viable and made the disciplined founder call to pull the plug.",
          ],
        },
      ],
    },
    {
      id: "early-ventures",
      accent: "#38bdf8",
      kind: "case-study",
      title: "Mal3ab & PLASEA",
      subtitle: "Early product leadership",
      folderLabel: "Project archive",
      folderAction: "Read projects",
      category: "Student Ventures · 2020 – 2022",
      summary:
        "Early product strategy, team leadership, and go-to-market initiatives across a nationwide sports-booking marketplace concept and a seaweed sustainability venture.",
      facts: [
        { label: "Mal3ab", value: "Project Manager · Team of 15" },
        { label: "PLASEA", value: "Enactus Helwan · Sustainability" },
        { label: "Focus", value: "MVP scoping, BMC & GTM" },
      ],
      narrative: [
        {
          title: "Mal3ab | X Project (Nov 2020 – Aug 2021)",
          paragraphs: [
            "Led a team of 15 as Project Manager covering product strategy, MVP scoping, Business Model Canvas, and go-to-market planning for a football-field booking marketplace across Egypt. A similar concept later aired on Shark Tank, validating the original market insight.",
          ],
        },
        {
          title: "PLASEA | Enactus Helwan University (Apr 2021 – Sep 2022)",
          paragraphs: [
            "Contributed to MVP development, early-stage product iteration, and marketing segmentation for a sustainability initiative producing biodegradable plastic bags from seaweed.",
          ],
        },
      ],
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
        { value: "~10", label: "Early customers" },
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
        { value: "~100", label: "App downloads" },
        { value: "10", label: "Active chefs" },
        { value: "8", label: "Real orders" },
        { value: "2,865", label: "EGP order value" },
        { value: "287", label: "EGP commission earned" },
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
            "Completed three months of intensive banking and compliance training across strict verification workflows. Recognized early that the rigid, verification-heavy nature of the account wasn't the right fit for my strengths, and proactively requested a transfer to a more problem-solving-oriented account.",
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
    "Open to growth, product, and marketing leadership opportunities — based in Sheikh Zayed City, Giza, Egypt.",
  footer: {
    copyrightYear: "2026",
    finaleHeading: "See you around.",
    crowdName: "AMR.",
    crowdCaption: "Understand what people need. Build what they'll use.",
    crowdDescription:
      "Illustrated street scene with portrait standing among passersby.",
  },
};
