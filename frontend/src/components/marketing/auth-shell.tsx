"use client";

import { useTranslations } from "next-intl";
import { Brand } from "@/components/landing/chrome";
import { Dawn } from "@/components/landing/dawn";
import { OpenDemo } from "@/components/landing/open-demo";
import { RoosterWithEggs } from "@/components/rooster/rooster";
import { LanguageSwitcher } from "@/components/language-switcher";

/**
 * Signed-out pages: the sunrise and the rooster on one side, the form on
 * plain paper on the other. Pages with something to say there pass `brand`;
 * the rest offer the demo.
 */
export function AuthShell({ brand, children }: { brand?: React.ReactNode; children: React.ReactNode }) {
  const t = useTranslations("landing");
  const longest = Math.max(t("title1").length, t("title2").length);

  return (
    <div className="grid min-h-dvh grid-cols-[minmax(0,1fr)] bg-background text-foreground lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
      <section className="p-3 lg:p-4 lg:pr-0">
        <div className="dark relative isolate flex h-full min-h-[18.5rem] flex-col overflow-hidden rounded-[2.25rem] p-6 text-foreground lg:sticky lg:top-4 lg:h-[calc(100dvh-2rem)] lg:p-10">
          <Dawn className="-z-10" sunX={0.5} sunY={0.22} tilt={0.5} />
          {brand ? (
            <div className="hidden max-w-xl lg:block">{brand}</div>
          ) : (
            <div className="flex items-start justify-between gap-3 lg:block">
              <div className="lg:flex lg:items-start lg:justify-between lg:gap-6">
                <p
                  // On a phone the title shares its row with the button, so the longer line sets the size.
                  style={{ "--title": `calc((100vw - 13.5rem) / ${(longest * 0.56).toFixed(2)})` } as React.CSSProperties}
                  className="whitespace-nowrap font-display text-[length:min(2.25rem,var(--title))] font-bold leading-[0.9] tracking-tighter text-cream sm:text-5xl xl:text-7xl">
                  {t("title1")}
                  <br />
                  {t("title2")}
                </p>
                <p className="hidden max-w-[11.5rem] text-pretty rounded-2xl bg-ink px-4 py-2.5 text-sm leading-snug text-cream lg:block">{t("demoNote")}</p>
              </div>
              <OpenDemo tone="cream" size="sm" className="shrink-0 lg:hidden" />
              <OpenDemo tone="cream" className="mt-7 hidden lg:inline-flex" />
            </div>
          )}
          <RoosterWithEggs className="!absolute bottom-0 inset-x-0 -z-10 mx-auto w-[min(100%,21rem)] lg:w-[min(100%,98dvh)]" />
        </div>
      </section>

      <div className="flex min-w-0 flex-col">
        <header className="flex items-center justify-between px-5 pb-4 pt-[max(1.25rem,env(safe-area-inset-top))] sm:px-10">
          <Brand />
          <LanguageSwitcher />
        </header>
        <main className="grid flex-1 place-items-center px-5 pb-[max(2.5rem,env(safe-area-inset-bottom))] pt-4 sm:px-10">
          <div className="w-full max-w-md">{children}</div>
        </main>
      </div>
    </div>
  );
}
