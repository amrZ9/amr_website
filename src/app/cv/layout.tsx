import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "CV | Amr Ahmed A.Aziz",
  description:
    "Curriculum Vitae of Amr Ahmed A.Aziz — Growth & Marketing Strategist and Founder. View online or download PDF/DOCX.",
  alternates: {
    canonical: "/cv",
  },
  openGraph: {
    url: "/cv",
    title: "CV | Amr Ahmed A.Aziz",
    description:
      "Curriculum Vitae of Amr Ahmed A.Aziz — Growth & Marketing Strategist and Founder. View online or download PDF/DOCX.",
  },
};

export default function CvLayout({ children }: { children: React.ReactNode }) {
  return children;
}
