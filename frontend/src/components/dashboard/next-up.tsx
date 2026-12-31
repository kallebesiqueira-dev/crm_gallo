"use client";

import Image from "next/image";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { ArrowUpRight } from "lucide-react";
import { Dawn } from "@/components/landing/dawn";
import { useCurrentUser, useToday } from "@/lib/use-dashboard";
import { ActionIcon } from "@/lib/action-icons";
import { cn } from "@/lib/utils";

function partOfDay() {
  const hour = new Date().getHours();
  if (hour < 12) return "morning";
  return hour < 18 ? "afternoon" : "evening";
}

/** The first thing on the screen is the next thing to do. */
export function NextUp({ className }: { className?: string }) {
  const t = useTranslations("dashboard");
  const tAction = useTranslations("pipeline.actions");
  const locale = useLocale();
  const user = useCurrentUser().data;
  const { data: day, isLoading } = useToday();
  const deal = day?.overdue_deals[0] ?? day?.today_deals[0] ?? null;
  const late = !!day?.overdue_deals.length;

  return (
    <section
      data-testid="next-up"
      className={cn("magic magic-ink magic-in @container relative isolate flex min-h-[21rem] flex-col justify-between overflow-hidden rounded-[2rem] bg-ink p-6 text-white", className)}
    >
      <Dawn className="-z-10" sunX={0.78} sunY={0.34} />
      <div aria-hidden className="absolute inset-0 -z-10 bg-gradient-to-r from-ink/80 via-ink/45 to-transparent max-sm:to-ink/40" />
      <Image
        src="/landing/rooster.webp"
        alt=""
        width={1173}
        height={691}
        priority
        sizes="40rem"
        className="pointer-events-none absolute -right-28 bottom-0 -z-10 hidden h-[62%] max-h-52 w-auto max-w-none @lg:block @xl:-right-24 @xl:h-[76%] @xl:max-h-64 @2xl:-right-3 @4xl:right-4"
      />
      <h1 className="max-w-md text-balance font-display text-3xl font-semibold leading-none tracking-tight sm:text-4xl">
        {user ? t(partOfDay(), { name: user.full_name.split(" ")[0] }) : " "}
      </h1>

      <div className="max-w-sm pt-10 @lg:max-w-72 @4xl:max-w-sm">
        {deal ? (
          <>
            <p className="flex flex-wrap items-center gap-2 text-sm">
              {t("nextUp")}
              <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold text-ink ${late ? "bg-sun" : "bg-cream"}`}>
                {late ? t("late") : t("today")}
              </span>
            </p>
            <p className="mt-2 hyphens-auto text-balance font-display text-4xl font-bold leading-[0.95] tracking-tighter [overflow-wrap:anywhere] sm:text-5xl">
              {deal.title}
            </p>
            <p className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-base">
              {deal.next_action_type && (
                <span className="inline-flex items-center gap-1.5">
                  <ActionIcon type={deal.next_action_type} />
                  {tAction(deal.next_action_type)}
                </span>
              )}
              {deal.customer_name && <span>{deal.customer_name}</span>}
              <span className="font-semibold tabular-nums">
                {new Intl.NumberFormat(locale, {
                  style: "currency",
                  currency: deal.currency,
                  maximumFractionDigits: 0,
                }).format(deal.value)}
              </span>
            </p>
            <Go href={`/${locale}/pipeline/${deal.id}`}>{t("openDeal")}</Go>
          </>
        ) : (
          !isLoading && (
            <>
              <p className="text-balance font-display text-4xl font-bold leading-none tracking-tighter">{t("allClear")}</p>
              <Go href={`/${locale}/hoje`}>{t("seeDay")}</Go>
            </>
          )
        )}
      </div>
    </section>
  );
}

function Go({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      className="group mt-5 inline-flex items-center gap-3 rounded-full bg-cream py-1.5 pl-5 pr-1.5 font-semibold text-ink outline-none transition-transform hover:scale-[1.03] focus-visible:ring-4 focus-visible:ring-sun"
    >
      {children}
      <span className="grid h-9 w-9 place-items-center rounded-full bg-ink text-cream transition-transform duration-500 group-hover:rotate-45">
        <ArrowUpRight className="h-4 w-4" aria-hidden />
      </span>
    </Link>
  );
}
