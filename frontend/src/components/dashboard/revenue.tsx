"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { cn } from "@/lib/utils";

/** Won value by month. The current month is the headline and the gold bar. */
export function Revenue({
  months,
  format,
  className,
}: {
  months: { month: string; value_eur: number }[];
  format: (eur: number) => string;
  className?: string;
}) {
  const t = useTranslations("dashboard");
  const locale = useLocale();
  const [picked, setPicked] = useState<number | null>(null);

  const last = months.length - 1;
  const shown = picked ?? last;
  const value = months[shown]?.value_eur ?? 0;
  const before = months[last - 1]?.value_eur ?? 0;
  const top = Math.max(1, ...months.map((m) => m.value_eur));
  const name = (month: string, style: "long" | "narrow") =>
    new Date(`${month}-15T12:00:00Z`).toLocaleDateString(locale, { month: style });
  const change = before
    ? new Intl.NumberFormat(locale, { style: "percent", signDisplay: "always", maximumFractionDigits: 0 }).format(
        (months[last].value_eur - before) / before,
      )
    : null;

  return (
    <section
      style={{ "--i": 1 } as React.CSSProperties}
      className={cn("magic magic-ink magic-in flex min-h-[21rem] flex-col rounded-[2rem] bg-ink p-6 text-cream dark:bg-card", className)}
    >
      <h2 className="text-sm text-cream/75 first-letter:uppercase">
        {shown === last ? t("wonMonth") : name(months[shown].month, "long")}
      </h2>
      <p className="mt-1 font-display text-5xl font-bold tracking-tighter tabular-nums">{format(value)}</p>
      <p className="mt-2 min-h-5 text-sm text-sun">
        {shown === last && change ? t("vsLast", { value: change }) : ""}
      </p>
      <ul className="mt-auto flex h-36 items-end gap-0.5 pt-4" onPointerLeave={() => setPicked(null)}>
        {months.map((m, i) => (
          <li key={m.month} className="h-full flex-1">
            <button
              type="button"
              aria-label={`${name(m.month, "long")}: ${format(m.value_eur)}`}
              onPointerEnter={() => setPicked(i)}
              onFocus={() => setPicked(i)}
              onBlur={() => setPicked(null)}
              className="group flex h-full w-full flex-col justify-end gap-2 rounded-md px-0.5 outline-none focus-visible:ring-2 focus-visible:ring-sun"
            >
              <span className="flex flex-1 items-end">
                <span
                  style={{ height: `${Math.max(3, (m.value_eur / top) * 100)}%` }}
                  className={cn(
                    "w-full rounded-t-[0.4rem] transition-colors duration-300",
                    i === shown ? "bg-sun" : "bg-cream/25 group-hover:bg-sun",
                  )}
                />
              </span>
              <span aria-hidden className={cn("text-center text-xs", i === shown ? "text-cream" : "text-cream/60")}>
                {name(m.month, "narrow")}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
