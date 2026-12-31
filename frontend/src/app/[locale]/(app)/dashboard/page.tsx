"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { useLocale, useTranslations } from "next-intl";
import { ArrowUpRight, Check, Plus } from "lucide-react";
import { CurrencySwitcher } from "@/components/currency-switcher";
import { useCurrency } from "@/components/currency-provider";
import { DashboardCustomize } from "@/components/dashboard-customize";
import { Nest } from "@/components/dashboard/nest";
import { NextUp } from "@/components/dashboard/next-up";
import { Revenue } from "@/components/dashboard/revenue";
import { EntityAvatar } from "@/components/entity-avatar";
import { OnboardingChecklistWidget } from "@/components/onboarding-checklist";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { Task } from "@/lib/api";
import {
  useCompaniesPreview,
  useDashboardStats,
  useMyTasks,
  useQuotesPreview,
} from "@/lib/use-dashboard";
import { useUpdateTask } from "@/lib/use-tasks";
import { cn, dayDate, isPastDay } from "@/lib/utils";

const QUOTE_TONE: Record<string, string> = {
  accepted: "bg-emerald-500",
  sent: "bg-sun",
  declined: "bg-red-500",
  expired: "bg-red-500",
};

function useHiddenSections() {
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  useEffect(() => {
    try {
      const raw = localStorage.getItem("dashboard-hidden");
      if (raw) setHidden(new Set(JSON.parse(raw) as string[]));
    } catch {
      /* unreadable preference: show everything */
    }
  }, []);
  function toggle(key: string) {
    const next = new Set(hidden);
    if (!next.delete(key)) next.add(key);
    setHidden(next);
    try {
      localStorage.setItem("dashboard-hidden", JSON.stringify([...next]));
    } catch {
      /* storage blocked: the choice lasts until reload */
    }
  }
  return { hidden, toggle };
}

export default function DashboardPage() {
  const t = useTranslations("dashboard");
  const tQuote = useTranslations("quotes.statuses");
  const locale = useLocale();
  const { data: stats, isLoading, error } = useDashboardStats();
  const tasks = useMyTasks().data;
  const companies = useCompaniesPreview().data ?? [];
  const quotes = useQuotesPreview().data ?? [];
  const { hidden, toggle } = useHiddenSections();
  const { format } = useCurrency();
  const int = new Intl.NumberFormat(locale);

  const openTasks = useMemo(
    () =>
      (tasks ?? [])
        .filter((task) => task.status !== "done")
        .sort((a, b) => (a.due_date ?? "9").localeCompare(b.due_date ?? "9"))
        .slice(0, 5),
    [tasks],
  );

  // Raw amounts per currency, only when the open pipeline mixes them.
  const byCurrency = Object.entries(stats?.pipeline_value_by_currency ?? {});
  const breakdown =
    byCurrency.length > 1
      ? byCurrency
          .map(([currency, amount]) =>
            new Intl.NumberFormat(locale, { style: "currency", currency, maximumFractionDigits: 0 }).format(amount),
          )
          .join(" · ")
      : null;

  const figures = stats && [
    { label: t("pipelineValue"), value: format(stats.pipeline_value_eur), sub: breakdown, href: "pipeline" },
    {
      label: t("conversionRate"),
      value: new Intl.NumberFormat(locale, { style: "percent" }).format(stats.conversion_rate),
      href: "performance",
    },
    { label: t("totalLeads"), value: int.format(stats.total_leads), href: "leads" },
  ];

  return (
    // One grid for every row, so all the edges line up: three columns, two on
    // a tablet, one on a phone.
    <div className="mx-auto grid max-w-[100rem] grid-cols-1 gap-4 md:max-[1179px]:grid-cols-2 min-[1180px]:grid-cols-3">
      {error && (
        <div role="alert" className="col-span-full rounded-2xl border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {error.message}
        </div>
      )}

      <NextUp className="md:col-span-2" />
      {isLoading ? (
        <Skeleton className="min-h-[21rem] rounded-[2rem]" />
      ) : (
        !!stats?.monthly_revenue?.length && (
          <Revenue months={stats.monthly_revenue} format={format} className="md:max-[1179px]:order-2" />
        )
      )}

      <div className="col-span-full flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <CurrencySwitcher />
          <DashboardCustomize
            items={[
              { key: "activity", label: t("pipelineTasks") },
              { key: "clients", label: t("recentCompanies") },
            ]}
            hidden={hidden}
            onToggle={toggle}
          />
        </div>
        <Button asChild>
          <Link href={`/${locale}/tasks`}>
            <Plus className="h-4 w-4" />
            {t("newActivity")}
          </Link>
        </Button>
      </div>

      <OnboardingChecklistWidget locale={locale} />

      <Panel
        order={2}
        title={t("nest")}
        hint={t("nestHint")}
        href={`/${locale}/pipeline`}
        link={t("goToPipeline")}
        className={cn("md:col-span-2 md:max-[1179px]:order-4", hidden.has("activity") && "hidden")}
      >
        {isLoading ? (
          <Skeleton className="h-52 rounded-3xl" />
        ) : (
          <Nest funnel={stats?.pipeline_funnel ?? []} format={format} />
        )}
      </Panel>
      <dl className={cn("grid auto-rows-fr gap-4 md:max-[1179px]:order-3", hidden.has("activity") && "hidden")}>
        {(figures ?? [0, 1, 2]).map((f, i) =>
          typeof f === "number" ? (
            <Skeleton key={f} className="h-24 rounded-[2rem]" />
          ) : (
            <Link
              key={f.href}
              href={`/${locale}/${f.href}`}
              style={{ "--i": 3 + i } as React.CSSProperties}
              className="magic magic-in group flex items-center justify-between gap-3 rounded-[2rem] bg-card px-6 py-5 outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <div className="min-w-0">
                <dt className="text-sm text-muted-foreground">{f.label}</dt>
                <dd className="font-display text-3xl font-bold tracking-tighter tabular-nums">{f.value}</dd>
                {f.sub && <dd className="truncate text-xs text-muted-foreground">{f.sub}</dd>}
              </div>
              <ArrowUpRight className="h-5 w-5 shrink-0 text-muted-foreground transition-transform duration-500 group-hover:rotate-45" aria-hidden />
            </Link>
          ),
        )}
      </dl>

      <Panel
        order={6}
        title={t("myTasks")}
        href={`/${locale}/tasks?view=month`}
        link={t("viewCalendar")}
        className={cn("md:max-[1179px]:order-5", hidden.has("activity") && "hidden")}
      >
        {openTasks.length ? (
          <ul className="-mx-2">
            {openTasks.map((task) => (
              <TaskRow key={task.id} task={task} />
            ))}
          </ul>
        ) : (
          <Empty>{t("noTasks")}</Empty>
        )}
      </Panel>

      {/* Takes the place of the panels that were switched off. */}
      <Panel
        order={7}
        title={t("recentDocuments")}
        href={`/${locale}/quotes`}
        link={t("viewAll")}
        className={cn(
          "md:max-[1179px]:order-5",
          hidden.has("activity") !== hidden.has("clients") && "min-[1180px]:col-span-2",
          hidden.has("activity") && hidden.has("clients") && "md:col-span-full",
        )}
      >
        {quotes.length ? (
          <ul className="-mx-2">
            {quotes.slice(0, 5).map((quote) => (
              <li key={quote.id}>
                <Row href={`/${locale}/quotes/${quote.id}`}>
                  <span className={cn("h-2.5 w-2.5 shrink-0 rounded-full", QUOTE_TONE[quote.status] ?? "bg-muted-foreground")} />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium">{quote.title}</span>
                    <span className="block truncate text-sm text-muted-foreground">
                      {quote.number} · {tQuote(quote.status)}
                    </span>
                  </span>
                  <span className="shrink-0 tabular-nums">
                    {new Intl.NumberFormat(locale, {
                      style: "currency",
                      currency: quote.currency,
                      maximumFractionDigits: 0,
                    }).format(Number(quote.total))}
                  </span>
                </Row>
              </li>
            ))}
          </ul>
        ) : (
          <Empty>{t("noDocuments")}</Empty>
        )}
      </Panel>

      <Panel
        order={8}
        title={t("recentCompanies")}
        href={`/${locale}/companies`}
        link={t("viewAll")}
        className={cn(
          "md:max-[1179px]:order-5",
          !hidden.has("activity") && "md:max-[1179px]:col-span-2",
          hidden.has("clients") && "hidden",
        )}
      >
        {companies.length ? (
          <ul className="-mx-2">
            {companies.slice(0, 4).map((company) => (
              <li key={company.id}>
                <Row href={`/${locale}/companies/${company.id}`}>
                  <EntityAvatar
                    entityType="company"
                    entityId={company.id}
                    fallback={company.name.slice(0, 2).toUpperCase()}
                    size={40}
                  />
                  <span className="min-w-0">
                    <span className="block truncate font-medium">{company.name}</span>
                    <span className="block truncate text-sm text-muted-foreground">
                      {company.industry ?? company.country ?? "—"}
                    </span>
                  </span>
                </Row>
              </li>
            ))}
          </ul>
        ) : (
          <Empty>{t("noData")}</Empty>
        )}
      </Panel>
    </div>
  );
}

function TaskRow({ task }: { task: Task }) {
  const t = useTranslations("dashboard");
  const locale = useLocale();
  const update = useUpdateTask();
  const cache = useQueryClient();
  const late = !!task.due_date && isPastDay(task.due_date);

  function finish() {
    update.mutate(
      { id: task.id, payload: { status: "done" }, version: task.version },
      { onSuccess: () => cache.invalidateQueries({ queryKey: ["dashboard"] }) },
    );
  }

  return (
    <li className={cn("flex items-center gap-3 rounded-2xl px-2 py-1.5 transition-opacity", update.isPending && "opacity-40")}>
      <button
        type="button"
        aria-label={`${t("done")}: ${task.title}`}
        disabled={update.isPending}
        onClick={finish}
        className={cn(
          "group grid h-9 w-9 shrink-0 place-items-center rounded-full border-2 outline-none transition-colors hover:border-primary hover:bg-primary hover:text-primary-foreground focus-visible:ring-2 focus-visible:ring-ring",
          late ? "border-coral" : "border-border",
        )}
      >
        <Check className="h-4 w-4 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100" aria-hidden />
      </button>
      <span className="min-w-0 flex-1 text-pretty">{task.title}</span>
      {task.due_date && (
        <span className={cn("shrink-0 text-sm tabular-nums", late ? "font-semibold text-destructive" : "text-muted-foreground")}>
          {dayDate(task.due_date).toLocaleDateString(locale, { day: "numeric", month: "short" })}
        </span>
      )}
    </li>
  );
}

function Row({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      className="flex items-center gap-3 rounded-2xl px-2 py-2 outline-none transition-colors hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring"
    >
      {children}
    </Link>
  );
}

function Empty({ children }: { children: React.ReactNode }) {
  return <p className="py-10 text-center text-sm text-muted-foreground">{children}</p>;
}

function Panel({
  title,
  hint,
  href,
  link,
  className,
  order,
  children,
}: {
  /** Place in the opening animation. */
  order: number;
  title: string;
  hint?: string;
  href: string;
  link: string;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <section
      style={{ "--i": order } as React.CSSProperties}
      className={cn("magic magic-in min-w-0 rounded-[2rem] bg-card p-6", className)}
    >
      <div className="mb-4 flex items-start justify-between gap-4">
        <div>
          <h2 className="font-display text-xl font-semibold tracking-tight">{title}</h2>
          {hint && <p className="text-sm text-muted-foreground">{hint}</p>}
        </div>
        <Link
          href={href}
          aria-label={link}
          title={link}
          className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-accent outline-none transition-colors hover:bg-foreground hover:text-background focus-visible:ring-2 focus-visible:ring-ring"
        >
          <ArrowUpRight className="h-4 w-4" aria-hidden />
        </Link>
      </div>
      {children}
    </section>
  );
}
