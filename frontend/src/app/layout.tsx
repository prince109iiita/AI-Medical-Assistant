import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MedAssist AI — Intelligent Medical Assistant",
  description:
    "A real-time conversational AI medical assistant with voice input, emergency triage, and privacy-first design. Get general health information and guidance toward appropriate professional care.",
  keywords: [
    "medical assistant",
    "AI health",
    "symptom checker",
    "voice medical",
    "health AI",
  ],
  authors: [{ name: "MedAssist AI" }],
  openGraph: {
    title: "MedAssist AI — Intelligent Medical Assistant",
    description:
      "Real-time conversational AI for general health information and guidance.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
