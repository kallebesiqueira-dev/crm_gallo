"use client";

import { useTranslations } from "next-intl";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useLocale } from "next-intl";
import { Brand, LandingFooter } from "@/components/landing/chrome";
import { LanguageSwitcher } from "@/components/language-switcher";

/** Shared shell for the legal pages: paper, one reading column, the footer. */
export function LegalShell({
  title,
  lastUpdated,
  draft = false,
  children,
}: {
  title: string;
  lastUpdated: string;
  /** Still boilerplate: says so until a lawyer has read it. */
  draft?: boolean;
  children: React.ReactNode;
}) {
  const tLegal = useTranslations("legal");
  const locale = useLocale();

  return (
    <div className="light min-h-dvh bg-cream text-ink">
      <header className="sticky top-0 z-40 bg-cream/90 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[96rem] items-center justify-between gap-4 px-4 pb-3 pt-[max(0.75rem,env(safe-area-inset-top))]">
          <Brand />
          <div className="flex items-center gap-3">
            <Link
              href={`/${locale}`}
              className="hidden items-center gap-1.5 text-sm text-muted-foreground transition-colors hover:text-foreground sm:inline-flex"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              {tLegal("backToHome")}
            </Link>
            <LanguageSwitcher />
          </div>
        </div>
      </header>

      {/* Reading column */}
      <main className="relative mx-auto max-w-3xl px-6 py-16 sm:py-24">
        <div>
          <p className="text-sm font-medium text-primary">
            {tLegal("eyebrow")}
          </p>
          <h1 className="mt-3 text-balance font-display text-5xl font-bold leading-[0.95] tracking-tighter sm:text-7xl">
            {title}
          </h1>
          <p className="mt-4 text-sm text-muted-foreground">
            {tLegal("lastUpdated")}:{" "}
            <time dateTime={lastUpdated} className="text-foreground/80">
              {new Intl.DateTimeFormat(locale, {
                year: "numeric",
                month: "long",
                day: "numeric",
                timeZone: "UTC",
              }).format(new Date(lastUpdated))}
            </time>
          </p>
          {draft && <p className="mt-3 text-xs text-muted-foreground">{tLegal("templateNotice")}</p>}
        </div>

        {/* Content sections */}
        <div className="mt-12 space-y-10">{children}</div>

        {/* Back-to-home affordance at the bottom of the long read */}
        <div className="mt-16 border-t border-ink/15 pt-8">
          <Link
            href={`/${locale}`}
            className="inline-flex items-center gap-2 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground"
          >
            <ArrowLeft className="h-4 w-4" />
            {tLegal("backToHome")}
          </Link>
        </div>
      </main>

      <LandingFooter />
    </div>
  );
}

/**
 * Single labelled section inside a <LegalShell>. Keeps consistent
 * heading scale, spacing, and prose styling across pages.
 */
export function LegalSection({
  number,
  title,
  children,
}: {
  number: number;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="scroll-mt-24" id={`section-${number}`}>
      <h2 className="flex items-baseline gap-3 text-xl font-semibold tracking-tight sm:text-2xl">
        <span className="font-display text-sm font-medium text-primary">
          {number.toString().padStart(2, "0")}
        </span>
        {title}
      </h2>
      <div className="mt-4 space-y-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
        {children}
      </div>
    </section>
  );
}
