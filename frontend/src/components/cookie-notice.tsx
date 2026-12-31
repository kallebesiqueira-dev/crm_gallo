"use client";

import { useEffect, useId, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import { useLocale, useTranslations } from "next-intl";
import { X } from "lucide-react";
import { readConsent, saveConsent, useConsent, useConsentAsked } from "@/lib/consent";
import { cn } from "@/lib/utils";

const BUTTON =
  "min-h-12 rounded-full px-5 text-base font-medium outline-none transition-transform hover:scale-[1.02] focus-visible:ring-4 focus-visible:ring-sun";

/**
 * Asks before anything optional runs. Yes and no weigh the same, closing means
 * no, and the page stays usable meanwhile. The chat button steps aside.
 */
export function CookieNotice() {
  const t = useTranslations("cookieNotice");
  const locale = useLocale();
  const title = useId();
  const consent = useConsent();
  const asked = useConsentAsked();
  const [settled, setSettled] = useState(false);
  const [choosing, setChoosing] = useState(false);
  const [stats, setStats] = useState(false);
  const open = asked || (settled && consent === null);

  // The page gets a moment to itself first.
  useEffect(() => {
    const id = setTimeout(() => setSettled(true), 1200);
    return () => clearTimeout(id);
  }, []);
  useEffect(() => {
    if (!asked) return;
    setChoosing(true);
    setStats(readConsent() === "all");
  }, [asked]);
  useEffect(() => {
    document.documentElement.toggleAttribute("data-cookie-notice", open);
  }, [open]);

  const answer = (value: "all" | "essential") => {
    saveConsent(value);
    setChoosing(false);
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.section
          role="dialog"
          aria-labelledby={title}
          initial={{ opacity: 0, y: 48, scale: 0.94 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 48, scale: 0.94 }}
          transition={{ type: "spring", stiffness: 260, damping: 26 }}
          data-lenis-prevent
          className="fixed inset-x-3 bottom-[max(0.75rem,env(safe-area-inset-bottom))] z-[60] max-h-[calc(100dvh-1.5rem)] overflow-y-auto rounded-[2rem] bg-cream p-5 text-ink shadow-[0_2.5rem_5rem_-1.5rem_rgba(23,13,31,0.6)] ring-1 ring-ink/10 sm:inset-x-auto sm:bottom-6 sm:left-6 sm:w-[26rem] sm:p-6"
        >
          <button
            type="button"
            onClick={() => (consent ? answer(consent) : answer("essential"))}
            aria-label={t("close")}
            className="absolute right-4 top-4 grid h-10 w-10 place-items-center rounded-full outline-none transition-colors hover:bg-ink/10 focus-visible:ring-2 focus-visible:ring-dusk"
          >
            <X className="h-5 w-5" aria-hidden />
          </button>
          <div className="flex items-center gap-4 pr-10">
            <Image src="/landing/cookie.webp" alt="" width={360} height={360} className="h-20 w-20 shrink-0 sm:h-24 sm:w-24" />
            <h2 id={title} className="text-balance font-display text-2xl font-bold leading-none tracking-tight sm:text-[1.75rem]">
              {t("title")}
            </h2>
          </div>
          <p className="mt-3 text-pretty text-base leading-snug text-ink/75">
            {t("body")}{" "}
            <Link
              href={`/${locale}/cookies`}
              className="whitespace-nowrap rounded font-medium text-ink underline decoration-2 underline-offset-4 outline-none focus-visible:ring-2 focus-visible:ring-dusk"
            >
              {t("policy")}
            </Link>
          </p>

          {choosing && (
            <div className="mt-4 divide-y divide-ink/10 rounded-3xl bg-white px-4">
              <div className="flex items-center justify-between gap-4 py-3.5">
                <div>
                  <p className="font-medium">{t("essential")}</p>
                  <p className="text-sm text-ink/70">{t("essentialHint")}</p>
                </div>
                <span className="shrink-0 text-sm font-medium text-ink/70">{t("always")}</span>
              </div>
              <label className="flex cursor-pointer items-center justify-between gap-4 py-3.5">
                <span>
                  <span className="block font-medium">{t("stats")}</span>
                  <span className="block text-sm text-ink/70">{t("statsHint")}</span>
                </span>
                <input
                  type="checkbox"
                  role="switch"
                  checked={stats}
                  onChange={(event) => setStats(event.target.checked)}
                  className="peer sr-only"
                />
                <span
                  aria-hidden
                  className={cn(
                    "relative h-7 w-12 shrink-0 rounded-full transition-colors duration-300 peer-focus-visible:ring-4 peer-focus-visible:ring-sun",
                    stats ? "bg-dusk" : "bg-ink/30",
                  )}
                >
                  {/* The knob is an egg. */}
                  <span
                    className={cn(
                      "absolute left-1 top-1 h-5 w-[1.1rem] rounded-[50%_50%_50%_50%/60%_60%_40%_40%] transition-transform duration-300",
                      stats ? "translate-x-[1.35rem] bg-sun" : "bg-white",
                    )}
                  />
                </span>
              </label>
            </div>
          )}

          <div className="mt-5 grid grid-cols-2 gap-2">
            <button type="button" onClick={() => answer("essential")} className={cn(BUTTON, "bg-ink text-cream")}>
              {t("reject")}
            </button>
            <button type="button" onClick={() => answer("all")} className={cn(BUTTON, "bg-ink text-cream")}>
              {t("accept")}
            </button>
          </div>
          <button
            type="button"
            onClick={() => (choosing ? answer(stats ? "all" : "essential") : setChoosing(true))}
            className="mt-2 min-h-11 w-full rounded-full text-base font-medium outline-none transition-colors hover:bg-ink/5 focus-visible:ring-2 focus-visible:ring-dusk"
          >
            {choosing ? t("save") : t("choose")}
          </button>
        </motion.section>
      )}
    </AnimatePresence>
  );
}
