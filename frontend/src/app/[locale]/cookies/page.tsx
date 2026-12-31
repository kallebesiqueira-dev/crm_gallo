"use client";

import { useTranslations } from "next-intl";
import { LegalSection, LegalShell } from "@/components/marketing/legal-shell";
import { askConsent } from "@/lib/consent";

const EMAIL = "gallo-crm@hotmail.com";

/** What each group really stores, by name. */
const GROUPS = {
  essential: ["access_token", "refresh_token", "csrf_token", "ms_oauth_state", "google_oauth_state", "NEXT_LOCALE", "gallo_consent"],
  functional: ["theme", "gallo-sidebar-collapsed", "dashboard-hidden", "tasks-view"],
  analytics: ["ph_* (PostHog)"],
  marketing: [],
} as const;

const PARTNERS = [
  { name: "Stripe", key: "stripe", href: "https://stripe.com/cookie-settings" },
  { name: "Cloudflare", key: "cloudflare", href: "https://www.cloudflare.com/cookie-policy/" },
  { name: "PostHog", key: "posthog", href: "https://posthog.com/privacy" },
  { name: "Sentry", key: "sentry", href: "https://sentry.io/privacy/" },
] as const;

export default function CookiesPage() {
  const t = useTranslations("legal.cookies");

  return (
    <LegalShell title={t("title")} lastUpdated="2026-12-31">
      <p className="text-base leading-relaxed text-muted-foreground sm:text-lg">{t("intro")}</p>
      <button
        type="button"
        onClick={askConsent}
        className="min-h-12 rounded-full bg-ink px-6 text-base font-medium text-cream outline-none transition-transform hover:scale-[1.02] focus-visible:ring-4 focus-visible:ring-sun"
      >
        {t("manage")}
      </button>

      <LegalSection number={1} title={t("s1.title")}>
        <p>{t("s1.body")}</p>
      </LegalSection>

      <LegalSection number={2} title={t("s2.title")}>
        <p>{t("s2.body")}</p>
      </LegalSection>

      <LegalSection number={3} title={t("s3.title")}>
        <div className="space-y-3">
          {(Object.keys(GROUPS) as (keyof typeof GROUPS)[]).map((group) => (
            <div key={group} className="rounded-3xl bg-white p-5 sm:p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-display text-xl font-semibold tracking-tight text-ink">{t(`cat.${group}.label`)}</h3>
                <span className="rounded-full bg-ink px-3 py-1 text-xs font-medium text-cream">{t(`cat.${group}.when`)}</span>
              </div>
              <p className="mt-2">{t(`cat.${group}.body`)}</p>
              {GROUPS[group].length > 0 && (
                <ul className="mt-3 flex flex-wrap gap-1.5">
                  {GROUPS[group].map((name) => (
                    <li key={name} className="rounded-full bg-cream px-3 py-1 font-mono text-xs text-ink">
                      {name}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      </LegalSection>

      <LegalSection number={4} title={t("s4.title")}>
        <p>{t("s4.body")}</p>
        <ul className="space-y-1.5">
          {PARTNERS.map(({ name, key, href }) => (
            <li key={key}>
              <a href={href} target="_blank" rel="noopener noreferrer" className="font-medium text-ink underline underline-offset-4">
                {name}
              </a>
              : {t(`partners.${key}`)}
            </li>
          ))}
        </ul>
      </LegalSection>

      <LegalSection number={5} title={t("s5.title")}>
        <p>{t("s5.body")}</p>
      </LegalSection>

      <LegalSection number={6} title={t("s6.title")}>
        <p>{t("s6.body")}</p>
      </LegalSection>

      <LegalSection number={7} title={t("s7.title")}>
        <p>
          <a href={`mailto:${EMAIL}`} className="font-medium text-ink underline underline-offset-4">
            {EMAIL}
          </a>
        </p>
      </LegalSection>
    </LegalShell>
  );
}
