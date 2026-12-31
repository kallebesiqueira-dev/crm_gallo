"use client";

import type { ReactNode } from "react";
import Image from "next/image";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { Mail } from "lucide-react";
import { GiantName } from "@/components/landing/giant-name";
import { GitHubIcon } from "@/components/github-icon";
import { LinkedInIcon } from "@/components/linkedin-icon";
import { WhatsAppIcon } from "@/components/whatsapp-icon";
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

const LINK =
  "inline-flex min-h-10 items-center rounded text-base text-cream/75 outline-none transition-colors hover:text-sun focus-visible:ring-2 focus-visible:ring-sun";
const SOCIAL =
  "grid h-11 w-11 place-items-center rounded-full bg-cream/10 text-cream outline-none transition duration-300 hover:-translate-y-1 hover:bg-sun hover:text-ink focus-visible:ring-2 focus-visible:ring-sun motion-reduce:transform-none";

export function LandingFooter() {
  const t = useTranslations("marketing");
  const tLanding = useTranslations("landing");
  const tLegal = useTranslations("legal");
  const locale = useLocale();
  const columns = [
    {
      title: t("footerExplore"),
      links: [
        { href: "#inside", label: tLanding("menuProduct") },
        { href: "#pricing", label: tLanding("menuPlans") },
        { href: "/login", label: tLanding("signIn") },
      ],
    },
    {
      title: tLegal("eyebrow"),
      links: [
        { href: "/terms", label: t("footerTerms") },
        { href: "/privacy", label: t("footerPrivacy") },
        { href: "/cookies", label: t("footerCookies") },
        { href: "/security", label: t("footerSecurity") },
      ],
    },
  ];
  return (
    <footer className="relative isolate overflow-hidden bg-ink pt-14 text-cream sm:pt-20">
      <div className="mx-auto max-w-[96rem] px-6 sm:px-10">
        <div className="flex flex-col justify-between gap-12 md:flex-row">
          <div>
            <Brand />
            <p className="mt-5 max-w-xs text-pretty text-base text-cream/70">{tLanding("sub")}</p>
            <ul className="mt-6 flex gap-2.5">
              <li>
                <a href="https://wa.me/393717403464" target="_blank" rel="noopener" aria-label="WhatsApp" className={SOCIAL}>
                  <WhatsAppIcon className="h-5 w-5" />
                </a>
              </li>
              <li>
                <a
                  href="https://www.linkedin.com/in/kallebe-gallo-a55b01211"
                  target="_blank"
                  rel="noopener"
                  aria-label="LinkedIn"
                  className={SOCIAL}
                >
                  <LinkedInIcon className="h-5 w-5" />
                </a>
              </li>
              <li>
                <a
                  href="https://github.com/kallebesiqueira-dev/crm_gallo"
                  target="_blank"
                  rel="noopener"
                  aria-label="GitHub"
                  className={SOCIAL}
                >
                  <GitHubIcon className="h-5 w-5" />
                </a>
              </li>
              <li>
                <a href="mailto:gallo-crm@hotmail.com" aria-label="gallo-crm@hotmail.com" className={SOCIAL}>
                  <Mail className="h-5 w-5" aria-hidden />
                </a>
              </li>
            </ul>
          </div>
          <nav aria-label="Gallo CRM" className="grid grid-cols-2 gap-x-8 md:gap-x-20 lg:gap-x-28">
            {columns.map((column) => (
              <div key={column.title}>
                <h2 className="font-display text-lg font-semibold tracking-tight">{column.title}</h2>
                <ul className="mt-2">
                  {column.links.map((link) => (
                    <li key={link.href}>
                      <Link href={`/${locale}${link.href}`} className={LINK}>
                        {link.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        </div>
        <p className="mt-12 border-t border-cream/15 pt-6 text-sm leading-relaxed text-cream/70">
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
      </div>
      <GiantName />
    </footer>
  );
}
