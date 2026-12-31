import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { Landing } from "@/components/landing/landing";

// `/` and `/pricing` show the same screen; `/pricing` stays as a deep link.
export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "landing" });
  const title = `Gallo CRM · ${t("title1")} ${t("title2")}`;
  const description = t("sub");
  const images = [{ url: "/landing/og.jpg", width: 1200, height: 630 }];
  return {
    title,
    description,
    openGraph: { title, description, images, locale, type: "website" },
    twitter: { card: "summary_large_image", title, description, images },
  };
}

export default Landing;
