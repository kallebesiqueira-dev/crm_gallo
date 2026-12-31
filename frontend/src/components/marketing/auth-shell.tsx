"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { Brand } from "@/components/landing/chrome";
import { Dawn } from "@/components/landing/dawn";
import { OpenDemo } from "@/components/landing/open-demo";
import { LanguageSwitcher } from "@/components/language-switcher";

/**
 * Signed-out pages: the sunrise and the rooster on one side, the form on
 * plain paper on the other. Pages with something to say there pass `brand`;
 * the rest offer the demo.
 */
export function AuthShell({ brand, children }: { brand?: React.ReactNode; children: React.ReactNode }) {
  const t = useTranslations("landing");

  return (
    <div className="grid min-h-dvh bg-background text-foreground lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
      <section className="p-3 lg:p-4 lg:pr-0">
        <div className="dark relative isolate flex h-full flex-col overflow-hidden rounded-[2.25rem] p-6 text-foreground lg:sticky lg:top-4 lg:h-[calc(100dvh-2rem)] lg:p-10">
          <Dawn className="-z-10" sunX={0.5} sunY={0.22} tilt={0.5} />
          {brand ? (
            <div className="hidden max-w-xl lg:block">{brand}</div>
          ) : (
            <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4 lg:block">
              <p className="font-display text-4xl font-bold leading-[0.9] tracking-tighter text-cream sm:text-5xl xl:text-7xl">
                {t("title1")}
                <br />
                {t("title2")}
              </p>
              <OpenDemo tone="cream" className="lg:mt-7" />
              <p className="hidden w-fit max-w-sm rounded-3xl bg-ink px-5 py-2.5 text-base text-cream lg:mt-4 lg:block">{t("demoNote")}</p>
            </div>
          )}
          <Image
            src="/landing/rooster.webp"
            alt=""
            width={1173}
            height={691}
            priority
            sizes="(min-width: 1024px) 55vw, 1px"
            className="pointer-events-none absolute inset-x-0 bottom-0 -z-10 mx-auto hidden h-auto max-h-[56%] w-full object-contain object-bottom lg:block"
          />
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
