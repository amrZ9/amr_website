import type { Metadata } from "next";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "CV | Amr Ahmed A.Aziz",
  description:
    "Curriculum Vitae of Amr Ahmed A.Aziz — Growth & Marketing Strategist and Founder. View online or download PDF/DOCX.",
  path: "/cv",
});

export default function CvLayout({ children }: { children: React.ReactNode }) {
  return children;
}
