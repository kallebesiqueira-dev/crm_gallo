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
  const night = useTransform(scrollYProgress, [0, 0.85], ["100%", "0%"]);
  const stage = (i: number) => t(`walk${i + 1}` as "walk1");
  const last = Math.max(0, lit - 1);

  return (
    <div ref={ref} className="magic magic-ink overflow-hidden rounded-[2.25rem] bg-[#0d0614] text-cream">
      <h2 className="relative z-10 mx-auto max-w-3xl text-balance px-6 pt-14 text-center font-display text-4xl font-semibold leading-none tracking-tight sm:text-6xl">
        {t("walkTitle")}
      </h2>
      <div className="relative mt-6 aspect-[1.92] sm:-mt-[5%]">
        <Image src="/landing/row.webp" alt="" fill sizes="(min-width: 1536px) 94rem, 97vw" className="object-cover" />
        <motion.div
          aria-hidden
          style={{ width: night }}
          className="absolute inset-y-0 right-0 bg-[#0d0614]/75 [mask-image:linear-gradient(90deg,transparent,black_18%)]"
        />
        <ol className="max-sm:sr-only">
          {EGGS.map((left, i) => (
            <li
              key={left}
              style={{ left: `${left}%` }}
              className={cn(
                "absolute bottom-[9%] -translate-x-1/2 cursor-default whitespace-nowrap font-display font-medium tracking-tight transition-all duration-500 hover:!-translate-y-2 hover:text-sun hover:!opacity-100 sm:text-lg lg:text-2xl",
                i < lit ? "opacity-100" : "translate-y-2 opacity-40",
                i === EGGS.length - 1 && i < lit && "text-sun",
              )}
            >
              {stage(i)}
            </li>
          ))}
        </ol>
      </div>
      {/* A phone has no room for five names in a row: the lit one stands alone. */}
      <p
        aria-hidden
        className={cn(
          "pb-10 pt-6 text-center font-display text-4xl font-semibold tracking-tight transition-colors duration-500 sm:hidden",
          last === EGGS.length - 1 && "text-sun",
        )}
      >
        {stage(last)}
      </p>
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
            "relative -ml-32 -mt-36 h-64 w-64 overflow-hidden rounded-[1.75rem] bg-ink shadow-2xl transition-all duration-500",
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
                image === "rooster-bust" ? "object-contain object-bottom pt-3" : "object-cover",
                i === active ? "opacity-100" : "opacity-0",
              )}
            />
          ))}
        </div>
      </motion.div>
    </div>
  );
}

/** Two giant lines that slide towards each other, never past the edges. */
export function PushLines() {
  const t = useTranslations("landing");
  const ref = useRef<HTMLDivElement>(null);
  const reduced = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start end", "end start"] });
  // `left: p%` with `x: -p%` keeps both ends inside, whatever the language.
  const down = useTransform(scrollYProgress, [0.1, 0.9], reduced ? ["0%", "0%"] : ["0%", "100%"]);
  const downBack = useTransform(scrollYProgress, [0.1, 0.9], reduced ? ["0%", "0%"] : ["0%", "-100%"]);
  const up = useTransform(scrollYProgress, [0.1, 0.9], reduced ? ["100%", "100%"] : ["100%", "0%"]);
  const upBack = useTransform(scrollYProgress, [0.1, 0.9], reduced ? ["-100%", "-100%"] : ["-100%", "0%"]);
  const longest = Math.max(t("push1").length, t("push2").length);
  const line = "relative w-fit whitespace-nowrap font-display font-bold leading-none tracking-tighter text-[length:var(--line)]";
  return (
    <div ref={ref} className="px-2 [container-type:inline-size]">
      <div style={{ "--line": `min(9rem, ${(152 / longest).toFixed(2)}cqw)` } as React.CSSProperties}>
        <motion.p
          style={{ left: down, x: downBack }}
          className={cn(line, "text-ink/25 line-through decoration-coral decoration-[0.06em]")}
        >
          {t("push1")}
        </motion.p>
        <motion.p style={{ left: up, x: upBack }} className={line}>
          {t("push2")}
        </motion.p>
      </div>
    </div>
  );
}

// A photo for each kind of screen, each one ending where a row of cards ends.
const SCREENS = [
  { name: "dashboard-phone", width: 780, height: 1584, sizes: "23rem", className: "sm:hidden" },
  { name: "dashboard-tablet", width: 1251, height: 1979, sizes: "42rem", className: "max-sm:hidden lg:hidden" },
  { name: "dashboard", width: 1800, height: 1619, sizes: "72rem", className: "max-lg:hidden" },
];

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
    <div ref={ref} className="relative px-4 py-10 [perspective:1400px] sm:px-10 sm:py-14 lg:px-14 lg:py-20">
      <motion.div
        style={{ rotateX, scale, transformOrigin: "50% 100%" }}
        className="mx-auto max-w-[23rem] overflow-hidden rounded-[1.5rem] shadow-[0_2rem_6rem_-1rem_rgba(23,13,31,0.7)] ring-1 ring-ink/10 sm:max-w-2xl lg:max-w-6xl lg:rounded-[1.75rem]"
      >
        {SCREENS.map(({ name, width, height, sizes, className }) => (
          <Image
            key={name}
            src={`/landing/${name}-${language}.webp`}
            alt={t("screenAlt")}
            width={width}
            height={height}
            sizes={sizes}
            className={cn("h-auto w-full", className)}
          />
        ))}
      </motion.div>
    </div>
  );
}

/** The golden egg grows out of the ground, always whole. */
export function SunriseEgg() {
  const ref = useRef<HTMLDivElement>(null);
  const reduced = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start end", "end end"] });
  const scale = useTransform(scrollYProgress, [0.2, 1], reduced ? [1, 1] : [0.55, 1]);
  return (
    <motion.div ref={ref} aria-hidden style={{ scale, transformOrigin: "50% 100%" }} className="mx-auto w-52 pb-8 sm:w-60 sm:pb-12">
      <Image data-tilt="14" src="/landing/egg.webp" alt="" width={640} height={825} className="h-auto w-full" />
    </motion.div>
  );
}
