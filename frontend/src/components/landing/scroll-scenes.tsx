"use client";

import { useRef, useState } from "react";
import Image from "next/image";
import {
  motion,
  useMotionValue,
  useMotionValueEvent,
  useReducedMotion,
  useScroll,
  useSpring,
  useTransform,
} from "framer-motion";
import { useLocale, useTranslations } from "next-intl";
import { cn } from "@/lib/utils";

const EASE = [0.22, 1, 0.36, 1] as const;

/** A sentence that comes into focus one word at a time. */
export function Statement() {
  const t = useTranslations("landing");
  const text = t("statement");
  return (
    <p
      aria-label={text}
      className="mx-auto max-w-5xl text-balance text-center font-display text-4xl font-semibold leading-[1.04] tracking-tight sm:text-6xl lg:text-7xl"
    >
      {text.split(" ").map((word, i) => (
        <motion.span
          key={i}
          aria-hidden
          initial={{ opacity: 0, filter: "blur(12px)", y: 14 }}
          whileInView={{ opacity: 1, filter: "blur(0px)", y: 0 }}
          viewport={{ once: true, margin: "0px 0px -12% 0px" }}
          transition={{ duration: 0.6, delay: i * 0.06, ease: EASE }}
          className="inline-block whitespace-pre"
        >
          {word}{" "}
        </motion.span>
      ))}
    </p>
  );
}

// Horizontal centre of each egg in row.webp, in percent.
const EGGS = [14.1, 30.3, 46.4, 62.5, 80.9];

/** Five eggs, one per stage. Scrolling lights them up to the golden one. */
export function EggWalk() {
  const t = useTranslations("landing");
  const ref = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start 0.75", "end 0.9"] });
  const [lit, setLit] = useState(0);
  useMotionValueEvent(scrollYProgress, "change", (v) =>
    setLit(Math.min(EGGS.length, Math.floor(v * (EGGS.length + 0.6)))),
  );
  // On a phone the picture is wider than the screen, so it walks sideways.
  const x = useTransform(scrollYProgress, [0.1, 1], ["0%", "-55%"]);
  const night = useTransform(scrollYProgress, [0, 0.85], ["100%", "0%"]);

  return (
    <div ref={ref} className="magic magic-ink overflow-hidden rounded-[2.25rem] bg-[#0d0614] text-cream">
      <h2 className="relative z-10 mx-auto max-w-3xl text-balance px-6 pt-14 text-center font-display text-4xl font-semibold leading-none tracking-tight sm:text-6xl">
        {t("walkTitle")}
      </h2>
      <motion.div style={{ x }} className="relative w-[222%] sm:-mt-[5%] sm:w-full sm:!transform-none">
        <div className="relative aspect-[1.92]">
          <Image src="/landing/row.webp" alt="" fill sizes="(min-width: 640px) 90rem, 222vw" className="object-cover" />
          <motion.div
            aria-hidden
            style={{ width: night }}
            className="absolute inset-y-0 right-0 bg-[#0d0614]/75 [mask-image:linear-gradient(90deg,transparent,black_18%)]"
          />
          <ol>
            {EGGS.map((left, i) => (
              <li
                key={left}
                style={{ left: `${left}%` }}
                className={cn(
                  "absolute bottom-[9%] -translate-x-1/2 cursor-default whitespace-nowrap hover:!-translate-y-2 hover:text-sun hover:!opacity-100 font-display text-sm font-medium tracking-tight transition-all duration-500 sm:text-lg lg:text-2xl",
                  i < lit ? "opacity-100" : "translate-y-2 opacity-40",
                  i === EGGS.length - 1 && i < lit && "text-sun",
                )}
              >
                {t(`walk${i + 1}` as "walk1")}
              </li>
            ))}
          </ol>
        </div>
      </motion.div>
    </div>
  );
}

const ROWS = ["clock", "nest", "chat", "quote", "rooster-bust"] as const;

/** Big names, tiny labels. A picture follows the pointer. */
export function BigRows() {
  const t = useTranslations("landing");
  const [active, setActive] = useState<number | null>(null);
  const px = useMotionValue(0);
  const py = useMotionValue(0);
  const x = useSpring(px, { stiffness: 180, damping: 24 });
  const y = useSpring(py, { stiffness: 180, damping: 24 });

  return (
    <div
      className="relative"
      onPointerMove={(e) => {
        const box = e.currentTarget.getBoundingClientRect();
        px.set(e.clientX - box.left);
        py.set(e.clientY - box.top);
      }}
      onPointerLeave={() => setActive(null)}
    >
      <p className="pb-6 text-sm font-medium text-ink/70">{t("rowsLabel")}</p>
      <ul>
        {ROWS.map((image, i) => (
          <motion.li
            key={image}
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "0px 0px -8% 0px" }}
            transition={{ duration: 0.7, ease: EASE }}
            onPointerEnter={(e) => e.pointerType === "mouse" && setActive(i)}
            className="group flex flex-wrap items-baseline justify-between gap-x-6 border-t border-ink/15 py-5 last:border-b sm:py-7"
          >
            <span className="font-display text-[clamp(2.75rem,8.4vw,7rem)] font-semibold leading-[0.95] tracking-tighter transition-transform duration-500 ease-out group-hover:translate-x-4">
              {t(`row${i + 1}T` as "row1T")}
            </span>
            <span className="text-base text-ink/70 sm:text-lg">{t(`row${i + 1}D` as "row1D")}</span>
          </motion.li>
        ))}
      </ul>
      <motion.div
        aria-hidden
        style={{ x, y }}
        className="pointer-events-none absolute left-0 top-0 z-10 hidden [@media(hover:hover)]:block"
      >
        <div
          className={cn(
            "relative -ml-32 -mt-40 h-72 w-64 overflow-hidden rounded-[1.75rem] bg-ink shadow-2xl transition-all duration-500",
            active === null ? "scale-75 opacity-0" : "rotate-3 scale-100 opacity-100",
          )}
        >
          {ROWS.map((image, i) => (
            <Image
              key={image}
              src={`/landing/${image}.webp`}
              alt=""
              fill
              sizes="16rem"
              className={cn(
                "transition-opacity duration-300",
                image === "rooster-bust" ? "scale-110 object-cover pt-8" : "object-cover",
                i === active ? "opacity-100" : "opacity-0",
              )}
            />
          ))}
        </div>
      </motion.div>
    </div>
  );
}

/** Two giant lines that slide towards each other. */
export function PushLines() {
  const t = useTranslations("landing");
  const ref = useRef<HTMLDivElement>(null);
  const reduced = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start end", "end start"] });
  const left = useTransform(scrollYProgress, [0, 0.5, 1], reduced ? ["0%", "0%", "0%"] : ["-32%", "0%", "14%"]);
  const right = useTransform(scrollYProgress, [0, 0.5, 1], reduced ? ["0%", "0%", "0%"] : ["32%", "0%", "-14%"]);
  const line = "font-display font-bold leading-[0.95] tracking-tighter text-[clamp(2.4rem,9.5vw,9rem)]";
  return (
    <div ref={ref} className="overflow-hidden py-4">
      <motion.p style={{ x: left }} className={cn(line, "text-ink/25 line-through decoration-coral decoration-[0.06em]")}>
        {t("push1")}
      </motion.p>
      <motion.p style={{ x: right }} className={cn(line, "text-right text-ink")}>
        {t("push2")}
      </motion.p>
    </div>
  );
}

/** The real dashboard, leaning back until it is read. */
export function Screen() {
  const t = useTranslations("landing");
  const locale = useLocale();
  // The demo speaks German to Romansh readers too.
  const language = locale === "rm" ? "de" : locale;
  const ref = useRef<HTMLDivElement>(null);
  const reduced = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start end", "center center"] });
  const rotateX = useTransform(scrollYProgress, [0, 1], reduced ? [0, 0] : [28, 0]);
  const scale = useTransform(scrollYProgress, [0, 1], reduced ? [1, 1] : [0.86, 1]);
  return (
    <div ref={ref} className="relative px-4 pt-14 [perspective:1400px] sm:px-14 sm:pt-20">
      <motion.div
        style={{ rotateX, scale, transformOrigin: "50% 100%" }}
        className="mx-auto max-w-6xl overflow-hidden rounded-t-[1.25rem] shadow-[0_-10px_80px_-10px_rgba(23,13,31,0.55)] sm:rounded-t-[1.75rem]"
      >
        <Image
          src={`/landing/dashboard-${language}.webp`}
          alt={t("screenAlt")}
          width={1800}
          height={1125}
          sizes="(min-width: 1200px) 72rem, 94vw"
          className="hidden h-auto w-full sm:block"
        />
        <Image
          src={`/landing/dashboard-phone-${language}.webp`}
          alt={t("screenAlt")}
          width={780}
          height={1200}
          sizes="94vw"
          className="h-auto w-full sm:hidden"
        />
      </motion.div>
    </div>
  );
}

/** The golden egg comes up like the sun. */
export function SunriseEgg() {
  const ref = useRef<HTMLDivElement>(null);
  const reduced = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start end", "end end"] });
  const y = useTransform(scrollYProgress, [0.2, 1], reduced ? ["0%", "0%"] : ["70%", "0%"]);
  return (
    <div ref={ref} aria-hidden className="relative mx-auto h-56 w-full max-w-md overflow-hidden sm:h-72">
      <motion.div style={{ y }} className="absolute inset-x-0 top-0">
        <Image
          data-tilt="14"
          src="/landing/egg.webp" alt="" width={640} height={840} className="mx-auto h-auto w-64 sm:w-80" />
      </motion.div>
    </div>
  );
}
