import type { Metadata } from "next";
import Script from "next/script";
import SiteAnalytics from "@/components/SiteAnalytics";
import { profile } from "@/data/profile";
import { GA_MEASUREMENT_ID } from "@/lib/analytics";
import "./globals.css";
import "./artcraft-motion.css";
import "./blog.css";
import "./midnight-atmosphere.css";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://www.amrz9.com";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: profile.meta.title,
  description: profile.meta.description,
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/icon.svg", type: "image/svg+xml" },
    ],
    shortcut: "/favicon.ico",
    apple: "/apple-touch-icon.png",
  },
  alternates: {
    canonical: "/",
    types: {
      "application/rss+xml": `${SITE_URL}/rss.xml`,
    },
  },
  openGraph: {
    title: profile.meta.title,
    description: profile.meta.description,
    url: SITE_URL,
    siteName: profile.fullName,
    type: "website",
    images: [
      {
        url: "/og-image.jpg",
        width: 1200,
        height: 630,
        alt: `${profile.fullName} — Growth & Marketing Strategist · Founder`,
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: profile.meta.title,
    description: profile.meta.description,
    creator: "@Amr_z9",
    images: ["/og-image.jpg"],
  },
};

const siteJsonLd = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Person",
      "@id": `${SITE_URL}/#person`,
      name: profile.fullName,
      alternateName: ["Amr Ahmed", "AMRz9"],
      url: SITE_URL,
      image: `${SITE_URL}/amr-portrait.jpg`,
      jobTitle: "Growth & Marketing Strategist · Founder",
      address: {
        "@type": "PostalAddress",
        addressLocality: "Giza",
        addressCountry: "EG",
      },
      alumniOf: [
        {
          "@type": "CollegeOrUniversity",
          name: "Arab Academy for Science, Technology & Maritime Transport (AASTMT)",
        },
        {
          "@type": "CollegeOrUniversity",
          name: "Helwan University",
        },
      ],
      worksFor: {
        "@type": "Organization",
        name: "DAZU (Bright Creations)",
      },
      knowsAbout: [
        "Growth Strategy",
        "Marketing Strategy",
        "Product Building",
        "AI-Assisted Product Development",
        "Go-to-Market Planning",
        "Venture Building",
      ],
      sameAs: [
        "https://www.linkedin.com/in/amr-z9/",
        "https://github.com/Amrz9",
        "https://x.com/Amr_z9",
        "https://www.instagram.com/amr_z9/",
        "https://t.me/amr_be9",
      ],
    },
    {
      "@type": "WebSite",
      "@id": `${SITE_URL}/#website`,
      url: SITE_URL,
      name: "AMRz9 — Amr Ahmed A.Aziz",
      description: profile.meta.description,
      publisher: {
        "@id": `${SITE_URL}/#person`,
      },
    },
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      data-theme="dark"
      style={{ ["--font-space-grotesk" as string]: "'Space Grotesk', sans-serif" }}
    >
      <head>
        <meta name="color-scheme" content="dark light" />
        <link rel="preconnect" href="https://www.googletagmanager.com" />
        <link rel="preconnect" href="https://www.google-analytics.com" />
        <script
          dangerouslySetInnerHTML={{
            __html: `try{var nt=new URLSearchParams(location.search).get("notrack");if(nt==="1"){localStorage.setItem("amrz9_notrack","1");}else if(nt==="0"){localStorage.removeItem("amrz9_notrack");}if(localStorage.getItem("amrz9_notrack")==="1"){window["ga-disable-${GA_MEASUREMENT_ID}"]=true;}}catch(e){}try{var t=localStorage.getItem("theme");if(t==="light"||t==="dark"){document.documentElement.setAttribute("data-theme",t);}if(sessionStorage.getItem("amrz9_preloader_seen")==="1"){document.documentElement.dataset.preloaderSeen="1";}}catch(e){}`,
          }}
        />
      </head>
      <body>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(siteJsonLd) }}
        />
        <Script
          src={`https://www.googletagmanager.com/gtag/js?id=${GA_MEASUREMENT_ID}`}
          strategy="afterInteractive"
        />
        <Script id="google-analytics" strategy="afterInteractive">
          {`
            window.dataLayer = window.dataLayer || [];
            function gtag(){dataLayer.push(arguments);}
            gtag('js', new Date());
            gtag('config', '${GA_MEASUREMENT_ID}');
          `}
        </Script>
        {children}
        <SiteAnalytics />
      </body>
    </html>
  );
}
