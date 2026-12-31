"use client";

import type { ReactNode } from "react";
import Image from "next/image";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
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
      <Image src="/landing/mark.webp" alt="" width={96} height={96} priority className="h-11 w-11 rounded-[0.95rem]" />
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

const LINK = "rounded outline-none transition-colors hover:text-sun focus-visible:ring-2 focus-visible:ring-sun";

export function LandingFooter() {
  const t = useTranslations("marketing");
  const tLanding = useTranslations("landing");
  const locale = useLocale();
  return (
    <footer className="bg-ink px-6 pb-[max(2rem,env(safe-area-inset-bottom))] pt-14 text-cream sm:px-10">
      <div className="mx-auto max-w-[90rem]">
        <div className="flex flex-wrap items-center justify-between gap-6">
          <Brand />
          <LanguageSwitcher />
        </div>
        <nav className="mt-10 flex flex-wrap gap-x-7 gap-y-3 text-base">
          {(
            [
              ["terms", "footerTerms"],
              ["privacy", "footerPrivacy"],
              ["cookies", "footerCookies"],
              ["security", "footerSecurity"],
            ] as const
          ).map(([path, key]) => (
            <Link key={path} href={`/${locale}/${path}`} className={LINK}>
              {t(key)}
            </Link>
          ))}
          <a href="https://github.com/kallebesiqueira-dev/crm_gallo" className={LINK}>
            {tLanding("source")}
          </a>
          <a href="https://wa.me/393717403464" className={LINK}>
            WhatsApp
          </a>
          <a href="mailto:gallo-crm@hotmail.com" className={LINK}>
            gallo-crm@hotmail.com
          </a>
        </nav>
        <p className="mt-10 border-t border-cream/15 pr-20 pt-6 text-sm leading-relaxed text-cream/70">
          © {new Date().getFullYear()} GALLO CRM S.r.l. · {t("footerVAT")} IT03270000777 · Via Statale 21, 21030
          Marchirolo (VA), Italia · AGPL-3.0
        </p>
      </div>
    </footer>
  );
}
