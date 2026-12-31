"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { useTranslations } from "next-intl";
import { ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

const EASE = [0.22, 1, 0.36, 1] as const;

/** Advances through `count` slides, resting while the pointer is over it. */
function useCarousel(count: number, every: number) {
  const reduced = useReducedMotion();
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  useEffect(() => {
    if (reduced || paused) return;
    const id = setTimeout(() => setIndex((i) => (i + 1) % count), every);
    return () => clearTimeout(id);
  }, [index, paused, reduced, count, every]);
  const hold = { onPointerEnter: () => setPaused(true), onPointerLeave: () => setPaused(false) };
  return { index, setIndex, hold };
}

const STATS = [
  { value: "7", key: "stat1" },
  { value: "1", key: "stat2" },
  { value: "€0", key: "stat3" },
  { value: "100%", key: "stat4" },
] as const;

export function StatDial() {
  const t = useTranslations("landing");
  const { index, setIndex, hold } = useCarousel(STATS.length, 3800);
  const stat = STATS[index];
  return (
    <div
      {...hold}
      data-tilt="7"
      className="magic magic-ink relative mx-auto grid aspect-square w-full max-w-sm place-items-center rounded-full bg-ink text-center text-cream"
    >
      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={stat.key}
          initial={{ opacity: 0, y: 24, filter: "blur(8px)" }}
          animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
          exit={{ opacity: 0, y: -24, filter: "blur(8px)" }}
          transition={{ duration: 0.45, ease: EASE }}
          className="px-8"
        >
          <p className="font-display text-7xl font-bold tracking-tighter text-sun sm:text-8xl">{stat.value}</p>
          <p className="mt-1 text-base text-cream/80">{t(stat.key)}</p>
        </motion.div>
      </AnimatePresence>
      <div className="absolute bottom-[11%] flex">
        {STATS.map((s, i) => (
          <button
            key={s.key}
            type="button"
            aria-label={t(s.key)}
            aria-current={i === index}
            onClick={() => setIndex(i)}
            className="grid h-6 w-6 place-items-center rounded-full outline-none focus-visible:ring-2 focus-visible:ring-sun"
          >
            <span
              className={cn(
                "h-2 rounded-full transition-all duration-500",
                i === index ? "w-5 bg-sun" : "w-2 bg-cream/30",
              )}
            />
          </button>
        ))}
      </div>
    </div>
  );
}

const CARDS = [
  { key: "cardToday", image: "clock", tone: "bg-coral text-ink" },
  { key: "cardFunnel", image: "nest", tone: "bg-sun text-ink" },
  { key: "cardTalk", image: "chat", tone: "bg-dusk text-cream" },
  { key: "cardQuote", image: "quote", tone: "bg-[#ffd9c2] text-ink" },
] as const;

export function CardDeck() {
  const t = useTranslations("landing");
  const { index, setIndex, hold } = useCarousel(CARDS.length, 5200);
  const card = CARDS[index];
  return (
    <div
      {...hold}
      data-tilt="3"
      className={cn(
        "group/deck magic relative flex h-full flex-col gap-5 rounded-[2.25rem] p-4 transition-colors duration-700 sm:flex-row",
        card.tone,
      )}
    >
      <div className="relative aspect-square shrink-0 self-start overflow-hidden rounded-[1.6rem] bg-ink max-sm:w-full sm:h-[23rem] sm:max-lg:h-80">
        {CARDS.map((c, i) => (
          <Image
            key={c.key}
            src={`/landing/${c.image}.webp`}
            alt=""
            fill
            sizes="(min-width: 1024px) 26rem, 90vw"
            className={cn(
              "object-cover transition-all duration-1000 ease-out",
              i === index ? "scale-100 opacity-100 group-hover/deck:scale-105" : "scale-110 opacity-0",
            )}
          />
        ))}
      </div>
      <div className="flex min-w-0 flex-1 flex-col justify-between gap-8 px-3 pb-2 pt-1 sm:py-4">
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={card.key}
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -18 }}
            transition={{ duration: 0.35, ease: EASE }}
          >
            <h3 className="font-display text-4xl font-semibold leading-[0.95] tracking-tight lg:text-6xl">{t(`${card.key}T`)}</h3>
            <p className="mt-3 max-w-[16rem] text-base lg:mt-4 lg:text-xl">{t(`${card.key}D`)}</p>
          </motion.div>
        </AnimatePresence>
        <div className="flex items-center justify-between gap-4">
          <div className="flex gap-1.5" aria-hidden>
            {CARDS.map((c, i) => (
              <span
                key={c.key}
                className={cn(
                  "h-1 rounded-full bg-current transition-all duration-500",
                  i === index ? "w-8" : "w-3 opacity-35",
                )}
              />
            ))}
          </div>
          <button
            type="button"
            aria-label={t("next")}
            onClick={() => setIndex((index + 1) % CARDS.length)}
            className="grid h-12 w-12 place-items-center rounded-full bg-ink text-cream outline-none transition-transform hover:scale-110 focus-visible:ring-4 focus-visible:ring-cream"
          >
            <ArrowRight className="h-5 w-5" aria-hidden />
          </button>
        </div>
      </div>
    </div>
  );
}
