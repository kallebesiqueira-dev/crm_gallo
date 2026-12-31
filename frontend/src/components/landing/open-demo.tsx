"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { ArrowUpRight, Egg } from "lucide-react";
import { api } from "@/lib/api";
import { setToken } from "@/lib/auth";
import { cn } from "@/lib/utils";

const TONES = {
  cream: { pill: "bg-cream text-ink", disc: "bg-ink text-cream" },
  ink: { pill: "bg-ink text-cream", disc: "bg-sun text-ink" },
};

/** One click: asks the API for a private sample workspace and walks in. */
export function OpenDemo({
  tone = "ink",
  size = "lg",
  className,
}: {
  tone?: keyof typeof TONES;
  size?: "sm" | "lg";
  className?: string;
}) {
  const t = useTranslations("landing");
  const locale = useLocale();
  const router = useRouter();
  const [state, setState] = useState<"idle" | "opening" | "error">("idle");
  const colors = TONES[tone];

  async function open() {
    setState("opening");
    try {
      const { token } = await api.openDemo(locale);
      setToken(token.access_token);
      router.push(`/${locale}/dashboard`);
    } catch {
      setState("error");
    }
  }

  return (
    <div className={cn("inline-flex max-w-full flex-col gap-2", className)}>
      <button
        type="button"
        onClick={open}
        disabled={state === "opening"}
        className={cn(
          "group inline-flex items-center justify-between gap-4 rounded-full font-display font-semibold tracking-tight outline-none transition-transform duration-300 hover:scale-[1.03] focus-visible:ring-4 focus-visible:ring-sun active:scale-[0.98] disabled:cursor-wait",
          size === "lg" ? "py-2 pl-7 pr-2 text-lg" : "py-1 pl-4 pr-1 text-sm",
          colors.pill,
        )}
      >
        <span className="whitespace-nowrap">{state === "opening" ? t("opening") : t("openDemo")}</span>
        <span
          className={cn(
            "grid shrink-0 place-items-center rounded-full transition-transform duration-500",
            size === "lg" ? "h-12 w-12" : "h-8 w-8",
            colors.disc,
            state !== "opening" && "group-hover:rotate-45",
          )}
        >
          {state === "opening" ? (
            <Egg className="h-1/2 w-1/2 animate-hatch" aria-hidden />
          ) : (
            <ArrowUpRight className="h-1/2 w-1/2" aria-hidden />
          )}
        </span>
      </button>
      {state === "error" && (
        <p role="alert" className="max-w-xs rounded-2xl bg-ink px-4 py-2 text-sm text-cream">
          {t("demoError")}
        </p>
      )}
    </div>
  );
}
