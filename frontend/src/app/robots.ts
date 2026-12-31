import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/site";

// Served at /robots.txt (excluded from the next-intl middleware by the dotted
// matcher). Allow the public marketing + legal pages; keep crawlers out of the
// API. The authed app pages redirect to login, so they expose nothing, but the
// sitemap intentionally lists only the indexable content routes.

export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/", disallow: "/api/" },
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
