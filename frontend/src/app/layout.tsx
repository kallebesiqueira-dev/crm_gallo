import "./globals.css";
import type { Metadata } from "next";
import { SITE_URL } from "@/lib/site";

export const metadata: Metadata = {
  // Absolute base so OpenGraph/canonical/sitemap-relative URLs resolve to the
  // production host instead of localhost (Next warns + emits bad OG URLs otherwise).
  metadataBase: new URL(SITE_URL),
  title: "Gallo CRM",
  description: "The CRM that crows when it is time to act.",
  // Favicon lives in /public (has an extension) so the next-intl middleware
  // matcher excludes it — the App Router `app/icon.png` convention serves at
  // `/icon` (no extension), which the middleware would 307-redirect to add a
  // locale, breaking the icon.
  icons: {
    icon: "/favicon.png",
    shortcut: "/favicon.png",
    apple: "/apple-icon.png",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return children;
}
