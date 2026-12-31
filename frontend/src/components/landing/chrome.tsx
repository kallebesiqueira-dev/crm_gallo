"use client";

import type { ReactNode } from "react";
import Image from "next/image";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { Mail } from "lucide-react";
import { GiantName } from "@/components/landing/giant-name";
import { LanguageSwitcher } from "@/components/language-switcher";
import { cn } from "@/lib/utils";

/** The rooster from the logo, plus the name set in type. */
export function Brand({ className }: { className?: string }) {
  const locale = useLocale();
  return (
    <Link
      href={`/${locale}`}
      className={cn(
        "inline-flex items-center gap-2.5 rounded-full outline-none focus-visible:ring-2 focus-visible:ring-sun",
        className,
      )}
    >
      <Image src="/landing/logo.webp" alt="" width={96} height={96} priority className="h-11 w-11 rounded-full" />
      <span className="font-display text-xl font-bold tracking-tight">Gallo CRM</span>
    </Link>
  );
}

const CORNER = {
  tl: { box: "left-0 top-0 rounded-br-[1.75rem]", a: "left-full top-0", b: "left-0 top-full", bite: "100% 100%" },
  bl: { box: "bottom-0 left-0 rounded-tr-[1.75rem]", a: "bottom-0 left-full", b: "bottom-full left-0", bite: "100% 0%" },
};

/** A bite out of a rounded panel, with the two inverted corners that sell it. */
export function Notch({ at, children, className }: { at: keyof typeof CORNER; children: ReactNode; className?: string }) {
  const c = CORNER[at];
  const inverted = { background: `radial-gradient(circle at ${c.bite}, transparent 1.7rem, #fbf5ec 1.75rem)` };
  return (
    <div className={cn("absolute z-20 bg-cream", c.box, className)}>
      <span aria-hidden className={cn("absolute h-7 w-7", c.a)} style={inverted} />
      <span aria-hidden className={cn("absolute h-7 w-7", c.b)} style={inverted} />
      {children}
    </div>
  );
}

const PILL =
  "inline-flex min-h-11 items-center justify-center rounded-full border text-center border-cream/20 px-5 text-base font-medium outline-none transition-colors hover:bg-cream hover:text-ink focus-visible:ring-2 focus-visible:ring-sun";

export function LandingFooter() {
  const t = useTranslations("marketing");
  const tLanding = useTranslations("landing");
  const locale = useLocale();
  return (
    <footer className="relative isolate overflow-hidden bg-ink pt-14 text-cream sm:pt-20">
      <div className="mx-auto max-w-[96rem] px-6 sm:px-10">
        <div className="flex flex-col justify-between gap-10 lg:flex-row">
          <div>
            <Brand />
            <p className="mt-5 max-w-xs text-pretty text-base text-cream/70">{tLanding("sub")}</p>
            <a
              href="mailto:gallo-crm@hotmail.com"
              className="mt-4 inline-flex items-center gap-2 rounded font-medium text-sun outline-none hover:underline focus-visible:ring-2 focus-visible:ring-sun"
            >
              <Mail className="h-4 w-4" aria-hidden />
              gallo-crm@hotmail.com
            </a>
          </div>
          <nav aria-label="Gallo CRM" className="grid grid-cols-2 content-start gap-2 sm:flex sm:max-w-2xl sm:flex-wrap lg:justify-end">
            <Link href={`/${locale}#inside`} className={PILL}>
              {tLanding("menuProduct")}
            </Link>
            <Link href={`/${locale}#pricing`} className={PILL}>
              {tLanding("menuPlans")}
            </Link>
            <Link href={`/${locale}/login`} className={PILL}>
              {tLanding("signIn")}
            </Link>
            <a href="https://wa.me/393717403464" className={PILL}>
              WhatsApp
            </a>
            <Link href={`/${locale}/terms`} className={PILL}>
              {t("footerTerms")}
            </Link>
            <Link href={`/${locale}/privacy`} className={PILL}>
              {t("footerPrivacy")}
            </Link>
            <Link href={`/${locale}/cookies`} className={PILL}>
              {t("footerCookies")}
            </Link>
            <Link href={`/${locale}/security`} className={PILL}>
              {t("footerSecurity")}
            </Link>
            <a href="https://github.com/kallebesiqueira-dev/crm_gallo" className={cn(PILL, "max-sm:col-span-2 max-sm:w-fit max-sm:justify-self-center")}>
              GitHub
            </a>
          </nav>
        </div>
        <div className="mt-12 flex items-center justify-between gap-x-6 border-t border-cream/15 pt-6 text-sm leading-relaxed text-cream/70">
          <p>
            {/* Never behind the year of the launch. */}
            © {Math.max(2027, new Date().getFullYear())} {t("footerBy", { name: "Kallebe Gallo" })}
            <br />
            {t.rich("footerProduct", {
              agency: (name) => (
                <a
                  href="https://ctrlagency.dev"
                  target="_blank"
                  rel="noopener"
                  className="rounded font-medium text-cream underline underline-offset-4 outline-none hover:text-sun focus-visible:ring-2 focus-visible:ring-sun"
                >
                  {name}
                </a>
              ),
            })}
          </p>
          <LanguageSwitcher />
        </div>
      </div>
      <GiantName />
    </footer>
  );
}
