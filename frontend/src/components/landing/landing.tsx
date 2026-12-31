"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { motion } from "framer-motion";
import { useLocale, useTranslations } from "next-intl";
import { ArrowDown } from "lucide-react";
import { CardDeck, StatDial } from "@/components/landing/bento";
import { Brand, LandingFooter, Notch } from "@/components/landing/chrome";
import { Dawn } from "@/components/landing/dawn";
import { FloatingMenu } from "@/components/landing/floating-menu";
import { OpenDemo } from "@/components/landing/open-demo";
import { Faq, Plans } from "@/components/landing/plans";
import {
  BigRows,
  EggWalk,
  PushLines,
  Screen,
  Statement,
  SunriseEgg,
} from "@/components/landing/scroll-scenes";
import { MagicField } from "@/components/magic-field";
import { LanguageSwitcher } from "@/components/language-switcher";
import { RoosterWithEggs } from "@/components/rooster/rooster";
import { SmoothScroll } from "@/components/marketing/smooth-scroll";

const LandingChatbot = dynamic(() => import("@/components/marketing/chatbot/landing-chatbot"), {
  ssr: false,
});

const EASE = [0.22, 1, 0.36, 1] as const;
const rise = (delay: number) => ({
  initial: { opacity: 0, y: 40, filter: "blur(14px)" },
  animate: { opacity: 1, y: 0, filter: "blur(0px)" },
  transition: { duration: 0.9, delay, ease: EASE },
});

/** The words flank the rooster, so their size depends on the longer one. */
function titleSize(...words: string[]) {
  const longest = Math.max(...words.map((w) => w.length));
  return {
    "--wide": `min(8.6cqw, ${(74 / longest).toFixed(2)}cqw)`,
    "--narrow": `min(21cqw, ${(150 / longest).toFixed(2)}cqw)`,
  } as React.CSSProperties;
}

function Hero() {
  const t = useTranslations("landing");
  const locale = useLocale();
  // He crows once he is up, and again whenever someone reaches for the demo.
  const [crow, setCrow] = useState(0);
  useEffect(() => {
    const id = setTimeout(() => setCrow(1), 1500);
    return () => clearTimeout(id);
  }, []);
  const word =
    "font-display font-bold leading-[0.86] tracking-[-0.055em] text-[length:var(--narrow)] lg:text-[length:var(--wide)]";

  return (
    <section
      className="relative isolate flex min-h-[40rem] flex-col overflow-hidden rounded-[2.25rem] rounded-tl-none text-cream [container-type:inline-size] lg:h-[calc(100svh-2rem)] lg:max-h-[58rem] lg:rounded-bl-none"
      style={titleSize(t("title1"), t("title2"))}
    >
      <Dawn className="-z-10" sunX={0.5} sunY={0.24} tilt={0.72} />
      <div aria-hidden className="absolute inset-x-0 top-0 -z-10 h-1/2 bg-gradient-to-b from-dusk via-dusk/60 to-transparent lg:hidden" />

      <Notch at="tl" className="py-2 pl-2 pr-5 text-ink">
        <Brand />
      </Notch>
      <header className="relative z-20 flex h-[4.5rem] items-center justify-end gap-1 pr-3 sm:gap-2 sm:pr-4">
        <nav className="hidden items-center gap-1 rounded-full bg-ink/25 p-1 text-sm font-medium backdrop-blur-md md:flex">
          <a href="#inside" className="rounded-full px-4 py-2 transition-colors hover:bg-cream hover:text-ink">
            {t("menuProduct")}
          </a>
          <a href="#pricing" className="rounded-full px-4 py-2 transition-colors hover:bg-cream hover:text-ink">
            {t("menuPlans")}
          </a>
          <Link
            href={`/${locale}/login`}
            className="rounded-full px-4 py-2 transition-colors hover:bg-cream hover:text-ink"
          >
            {t("signIn")}
          </Link>
        </nav>
        <Link
          href={`/${locale}/login`}
          className="grid h-10 place-items-center rounded-full bg-ink/25 px-4 text-sm font-medium backdrop-blur-md max-[24rem]:px-2.5 max-[24rem]:text-xs md:hidden"
        >
          {t("signIn")}
        </Link>
        <div className="rounded-full bg-ink/25 p-0.5 backdrop-blur-md [&_button:hover]:bg-cream [&_button:hover]:text-ink [&_button]:rounded-full">
          <LanguageSwitcher />
        </div>
      </header>

      <div className="relative z-10 flex flex-1 flex-col px-6 pt-8 lg:flex-row lg:justify-between lg:gap-4 lg:px-10 lg:pt-[7vh]">
        <h1 className="contents">
          <span className="lg:flex lg:w-1/2 lg:flex-col lg:items-start">
            <motion.span {...rise(0.05)} className={`block ${word}`}>
              {t("title1")}
            </motion.span>
            <motion.span
              {...rise(0.45)}
              className="mt-7 hidden max-w-[17rem] text-xl font-medium leading-snug tracking-tight lg:block"
            >
              {t("sub")}
            </motion.span>
          </span>
          <span className="lg:flex lg:w-1/2 lg:flex-col lg:items-end">
            <motion.span {...rise(0.18)} className={`block ${word}`}>
              {t("title2")}
            </motion.span>
          </span>
        </h1>
        <motion.div {...rise(0.55)} onPointerEnter={() => setCrow((n) => n + 1)} className="mt-6 lg:absolute lg:right-10 lg:mt-0" style={{ top: "calc(7vh + var(--wide) + 1.5rem)" }}>
          <p className="mb-6 max-w-[20rem] text-lg font-medium leading-snug lg:hidden">{t("sub")}</p>
          <OpenDemo tone="cream" className="lg:items-end" />
        </motion.div>
      </div>

      <motion.div
        initial={{ y: "22%", opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 1.2, delay: 0.15, ease: EASE }}
        className="pointer-events-none relative z-0 mx-2 mt-6 lg:absolute lg:inset-x-0 lg:bottom-0 lg:mx-auto lg:mt-0 lg:w-[min(70cqw,118vh,68rem)]"
      >
        <RoosterWithEggs alt={t("roosterAlt")} crow={crow} className="w-full" />
      </motion.div>

      <Notch at="bl" className="hidden pr-3 pt-3 lg:block">
        <a
          href="#nest"
          aria-label={t("scrollDown")}
          className="grid h-14 w-14 place-items-center rounded-full bg-ink text-cream outline-none transition-transform hover:translate-y-1 focus-visible:ring-4 focus-visible:ring-sun"
        >
          <ArrowDown className="h-5 w-5" aria-hidden />
        </a>
      </Notch>
    </section>
  );
}

export function Landing() {
  const t = useTranslations("landing");
  const locale = useLocale();
  return (
    <SmoothScroll>
      <div className="light bg-cream text-ink">
        <FloatingMenu />
        <MagicField>
        <main className="mx-auto max-w-[96rem] space-y-4 overflow-x-clip p-3 sm:p-4">
          <Hero />

          <section id="nest" className="grid scroll-mt-20 items-center gap-4 pt-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,2.1fr)]">
            <StatDial />
            <CardDeck />
          </section>

          <section className="px-2 py-24 sm:py-36">
            <Statement />
          </section>

          <EggWalk />

          <section className="px-2 py-20 sm:px-6 sm:py-32">
            <BigRows />
          </section>

          <section id="inside" className="relative isolate scroll-mt-20 overflow-hidden rounded-[2.25rem]">
            <Dawn className="-z-10" sunX={0.22} sunY={0.85} />
            <Screen />
          </section>

          <section className="py-16 sm:py-28">
            <PushLines />
          </section>

          <section id="pricing" className="scroll-mt-20 rounded-[2.25rem] bg-[#f3e6d6] p-5 sm:p-10">
            <Plans />
            <div className="mt-4">
              <Faq />
            </div>
          </section>

          <section className="relative isolate overflow-hidden rounded-[2.25rem] px-6 pt-16 text-center text-ink sm:pt-24">
            <Dawn className="-z-10" sunX={0.5} sunY={0.12} tilt={0.3} />
            <h2 className="text-balance font-display text-[clamp(3rem,9vw,8rem)] font-bold leading-[0.9] tracking-tighter text-cream">
              {t("ctaTitle")}
            </h2>
            <div className="mt-8 flex flex-col items-center gap-4">
              <OpenDemo tone="cream" className="items-center" />
              <p className="max-w-sm text-balance rounded-3xl bg-ink px-5 py-2.5 text-base text-cream">{t("demoNote")}</p>
              <Link
                href={`/${locale}/register`}
                className="mb-8 rounded font-medium text-ink underline decoration-2 underline-offset-4 outline-none focus-visible:ring-2 focus-visible:ring-ink"
              >
                {t("start")}
              </Link>
            </div>
            <SunriseEgg />
          </section>
        </main>
        </MagicField>
        <LandingFooter />
        <LandingChatbot />
      </div>
    </SmoothScroll>
  );
}
