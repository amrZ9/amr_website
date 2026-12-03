import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "NPC Hub | Internal",
  robots: {
    index: false,
    follow: false,
  },
};

export default function NpcHubLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
