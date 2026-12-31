"use client";

import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { EggShape } from "@/components/dashboard/egg";

const SMALL = 34;
const LARGE = 112;

/** The pipeline as a row of eggs. Shell area follows the value in the stage. */
export function Nest({
  funnel,
  format,
}: {
  funnel: { stage: string; count: number; value_eur: number }[];
  format: (eur: number) => string;
}) {
  const t = useTranslations("leads.stages");
  const locale = useLocale();
  const top = Math.max(1, ...funnel.map((s) => s.value_eur));
  return (
    <div className="@container -mx-2">
    <ol className="flex flex-col @xl:flex-row">
      {funnel.map((s) => {
        const height = s.value_eur ? SMALL + (LARGE - SMALL) * Math.sqrt(s.value_eur / top) : SMALL;
        return (
          <li key={s.stage} className="min-w-0 flex-1">
            <Link
              href={`/${locale}/pipeline`}
              className="group flex h-full items-center gap-4 rounded-3xl px-2 py-1.5 outline-none @xl:flex-col @xl:gap-0 @xl:pb-3 @xl:pt-4 @xl:text-center transition-colors hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring"
            >
              <span className="flex h-14 w-12 items-end justify-center @xl:h-32 @xl:w-auto">
                <span
                  style={{ "--egg": `${height}px`, opacity: s.count ? 1 : 0.35 } as React.CSSProperties}
                  className="h-[calc(var(--egg)/2)] origin-bottom @xl:h-[var(--egg)] transition-transform duration-500 ease-out group-hover:-rotate-6 group-hover:scale-105"
                >
                  <EggShape stage={s.stage} className="h-full w-auto drop-shadow-[0_10px_10px_rgba(23,13,31,0.22)]" />
                </span>
              </span>
              <span className="order-last ml-auto font-display @xl:order-none @xl:ml-0 @xl:mt-4 text-lg font-semibold tracking-tight tabular-nums">
                {format(s.value_eur)}
              </span>
              <span className="text-sm text-muted-foreground">
                {s.count} · {t(s.stage)}
              </span>
            </Link>
          </li>
        );
      })}
    </ol>
    </div>
  );
}
