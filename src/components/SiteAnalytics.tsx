"use client";

import { Analytics } from "@vercel/analytics/next";
import { SpeedInsights } from "@vercel/speed-insights/next";

// Devices opted out with /?notrack=1 (see layout.tsx) are not counted.
function isOptedOut() {
  try {
    return localStorage.getItem("amrz9_notrack") === "1";
  } catch {
    return false;
  }
}

export default function SiteAnalytics() {
  return (
    <>
      <Analytics beforeSend={(event) => (isOptedOut() ? null : event)} />
      <SpeedInsights />
    </>
  );
}
