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
        "Building the marketing function from scratch: audiences first, channels second, then a live launch.",
      story: [
        "I joined DAZU to build marketing from the ground up. Before touching acquisition, I documented our target audiences, defined user segments, and mapped the channels worth showing up on.",
        "With our agency, Media Republic, we went from plan to a live Facebook and Instagram launch in six weeks. I also reviewed the website and app the way a new user would, so what people saw matched what we promised.",
        "Since launch we've converted around 10 early customers, and I'm now building the email flows to carry that momentum forward.",
      ],
      highlights: [
        "Audience documentation, user segments, and a channel roadmap, built from zero.",
        "Plan to live Facebook and Instagram launch in 6 weeks, working with Media Republic.",
        "~10 early customers converted since launch, with email flows in progress.",
      ],
      stats: [
        { value: "~10", label: "Early customers" },
        { value: "3", label: "Business lines" },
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
        "In the 2 to 3 months after soft launch, with chefs handling their own delivery, the app drew ~100 downloads, 10 active chefs and 8 real orders worth 2,865 EGP, a 358 EGP average. The commission model worked in practice: 10% on those orders earned 287 EGP (the tier is 15% above 1,000 EGP). Small numbers, but the full loop worked: customers ordered, chefs accepted and cooked, orders were delivered, and the platform earned its cut.",
        "Delivery was still the bottleneck. I signed a contract with Paymob for online payments and agreed a partnership with Runners Co. for delivery. I built the Runners integration from my side and had it ready for their review and testing, but their team was mid-update on their own app and we never got to it. Neither integration went live. Building alone, I couldn't solve delivery at that scale, so I made the call to stop.",
      ],
      highlights: [
        "180+ chef conversations. Delivery, not features, was the real need.",
        "Shipped a customer app and chef dashboard to iOS and Android, built myself with Claude Code.",
        "Designed the revenue model (10% commission, 15% above 1,000 EGP) and validated it: 287 EGP earned on 2,865 EGP of real orders.",
        "Signed Paymob for payments and built the Runners Co. delivery integration on my side. Neither reached go-live.",
        "Negotiated a merger with a competitor. It didn't close.",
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
      id: "alorica-role",
      variant: "journey-masters",
      badge: "Part-Time",
      badgeVariant: "work",
      date: "May 2026 – Sep 2026",
      title: "Customer Service Agent",
      place: "Alorica",
      location: "QVC Account",
      description:
        "I took this job for steady income and flexible hours, to fund a laptop upgrade so I could keep building BetyChef.",
      story: [
        "On the QVC account I placed customer orders in real time while viewers watched the live shows. It's fast, accurate work, with a calm voice and a clean order every time.",
      ],
      highlights: [
        "Real-time order taking under live-show pace.",
        "Clear, patient phone communication with customers.",
        "Chose a role that protected my time for BetyChef.",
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
        "It started with a museum I couldn't find online. I turned it into a full venture plan, built the platform, and stopped when the one risk I'd ranked critical turned out to be real.",
      story: [
        "Egy-V started at the Gayer-Anderson Museum. I'd searched online beforehand and found almost nothing, then walked into a hidden gem. If an Egyptian struggles to find places like this, a tourist has no chance. As a college project I began with a catalog of Egypt's heritage sites, but it had nothing to charge for, so I shelved it.",
        "Months later, on a day off, it clicked: sell the tickets. The model was official ticket prices plus a 5–10% service fee, with personalised itineraries, verified stories in several languages, and a B2B side for travel agencies, hotels and schools (bulk tickets, group booking, subscriptions). I positioned it between Experience Egypt, which inspires but can't book, and Egypt Monuments, which sells tickets but doesn't guide the visit. I wrote a full business plan: market analysis, five traveller personas and five institutional segments, branding, a six-phase roadmap, and a risk register.",
        "Then I left Concentrix and hired a developer team. Within a month I had a working website and dashboard, with 30+ heritage sites built out. Selling tickets needs a licence, so I registered my own company, Anovera, and got my tax ID.",
        "My own plan had ranked access to government ticketing as the critical risk, so I tested it first. I called e-Finance for API access, and learned the state was already digitising ticket sales. I could keep fighting something far bigger than my scale and resources, or stop. I stopped, and took everything I'd learned into BetyChef.",
      ],
      highlights: [
        "Wrote a full business plan: market, 16 audience segments, brand, roadmap and risks.",
        "Designed a B2C and B2B model: ticket commission, agency subscriptions, and advertising.",
        "Built a working platform with 30+ heritage sites in a month.",
        "Registered Anovera and built the legal and tax foundations.",
        "Tested the critical risk first, found the state was moving first, and chose to stop.",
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
        "I joined after military service, when project roles were hard to land and I wanted to be working. Three accounts, three different environments, and a lot learned about customers and systems.",
      sections: [
        {
          title: "Booking.com",
          tag: "Phone · Hotel bookings, worldwide",
          paragraphs: [
            "My first time in a headset. I helped travellers around the world with their hotel bookings, and speaking to someone new from a different country on every call was the best part. I hit my targets consistently, until my team lost its leader and I moved to another account.",
          ],
        },
        {
          title: "HSBC",
          tag: "Banking · 3 months of training",
          paragraphs: [
            "I completed three months of training on a banking account. The verification-heavy nature of the work wasn't the right fit for me, so I asked to move rather than stay and coast.",
          ],
        },
        {
          title: "Expedia",
          tag: "Travel · 6 months",
          paragraphs: [
            "The steepest learning curve. I learned GDS platforms (Amadeus, Farelogix), fare logic and flight scheduling from scratch, and pushed through six months of it. Then I left to build Egy-V.",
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
      title: "Project Member · Fundraiser",
      place: "Enactus Helwan University",
      location: "Sustainability Ventures",
      description:
        "Two projects, two very different jobs: first raising money for a bamboo product, then helping build a seaweed-based plastic alternative from the ground up.",
      sections: [
        {
          title: "PLASEA",
          tag: "Project Member · Seaweed-based biodegradable bags",
          paragraphs: [
            "PLASEA turns seaweed waste into environmentally friendly plastic bags. I joined as a project member while the venture was brand new. My main job was sourcing the initial supplies to build the MVP, and I researched how the bags are produced, so we understood the process before we scaled anything.",
          ],
        },
        {
          title: "The bamboo project",
          tag: "Fundraiser · Reducing plastic waste",
          paragraphs: [
            "My first role. The project used bamboo to replace plastic products. I found sponsors and looked for cafés that would actually use the product. Not glamorous work, but it was real selling for a real customer.",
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
      stats: [{ value: "15", label: "People led" }],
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
      location: "Retail Hardware Sales",
      description:
        "My first job, selling computers at Al Bostan Mall. I spent three weeks just watching, then became a top performer, with a nickname to show for it.",
      stats: [
        { value: "~800K", label: "EGP monthly target (branch ~5M)" },
        { value: "Q3 2018", label: "Employee of the Month" },
      ],
      story: [
        "For my first three weeks I came in every day and watched, without selling anything. Then, one customer at a time, I got the hang of it, and within my first three months I was named Employee of the Month for Q3 2018. I carried a monthly target of around 800K EGP in a branch targeting about 5M.",
        "I sold mostly gaming laptops, and as they started trending, my colleagues began calling me \"Amr Gaming\".",
        "When the company opened a new branch at Genena Mall in Nasr City, I was picked to be one of the first people there. With no traction at the new branch, my sales dropped, and I eventually left to focus on my studies.",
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
