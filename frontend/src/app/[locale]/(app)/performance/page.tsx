"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Stat } from "@/components/ui/stat";
import { Segmented } from "@/components/ui/segmented";
import { Notice } from "@/components/notice";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { ChartTooltip } from "@/components/charts/tooltip";
import { CHART_COLORS, STAGE_COLORS } from "@/components/charts/palette";
import { useConfirm } from "@/components/confirm-dialog";
import { ReportsView } from "@/components/reports-view";
import { cn, dayDate, numberLocale } from "@/lib/utils";
import { type GoalMetric, type GoalPeriod, type SalesGoal } from "@/lib/api";
import {
  useCreateGoal,
  useDeleteGoal,
  useGoals,
  usePerformanceSummary,
} from "@/lib/use-performance";

const PERIODS: GoalPeriod[] = ["month", "quarter", "year"];

type AnalyticsTab = "performance" | "reports";

function firstOfMonth(): string {
  const d = new Date();
  return new Date(d.getFullYear(), d.getMonth(), 1).toISOString().slice(0, 10);
}

export default function PerformancePage() {
  const t = useTranslations("performance");
  const tCommon = useTranslations("common");
  const tNav = useTranslations("nav");
  const tReports = useTranslations("reports");
  const tStages = useTranslations("leads.stages");
  const locale = useLocale();
  const confirm = useConfirm();

  const [tab, setTab] = useState<AnalyticsTab>("performance");
  const [period, setPeriod] = useState<GoalPeriod>("month");

  // Tab mode: `?tab=reports` (the old /reports deep link) wins, then the last
  // choice from localStorage. Read in an effect — no useSearchParams, so the
  // page needs no Suspense boundary.
  useEffect(() => {
    try {
      const fromUrl = new URLSearchParams(window.location.search).get("tab");
      const stored = localStorage.getItem("analytics-tab");
      const wanted = fromUrl ?? stored;
      if (wanted === "reports" || wanted === "performance") setTab(wanted);
    } catch {
      /* stay on performance */
    }
  }, []);

  function switchTab(next: AnalyticsTab) {
    setTab(next);
    try {
      localStorage.setItem("analytics-tab", next);
      const url = new URL(window.location.href);
      url.searchParams.set("tab", next);
      window.history.replaceState(null, "", url.toString());
    } catch {
      /* non-fatal: tab still switches in-memory */
    }
  }
  const summaryQuery = usePerformanceSummary(period);
  const summary = summaryQuery.data ?? null;
  const goals = useGoals().data ?? [];
  const loading = summaryQuery.isLoading;
  const createGoal = useCreateGoal();
  const deleteGoalM = useDeleteGoal();
  const error =
    (summaryQuery.isError && (summaryQuery.error as Error).message) ||
    (createGoal.isError && (createGoal.error as Error).message) ||
    (deleteGoalM.isError && (deleteGoalM.error as Error).message) ||
    null;

  // Goal create form
  const [gPeriod, setGPeriod] = useState<GoalPeriod>("month");
  const [gMetric, setGMetric] = useState<GoalMetric>("revenue");
  const [gStart, setGStart] = useState(firstOfMonth());
  const [gTarget, setGTarget] = useState("");

  const moneyFmt = useMemo(
    () => new Intl.NumberFormat(locale, { style: "currency", currency: "EUR", maximumFractionDigits: 0 }),
    [locale],
  );
  const intFmt = useMemo(() => new Intl.NumberFormat(locale), [locale]);
  const pctFmt = useCallback(
    (n: number) => n.toLocaleString(numberLocale(locale), { style: "percent", maximumFractionDigits: 1 }),
    [locale],
  );

  async function handleCreateGoal(e: React.FormEvent) {
    e.preventDefault();
    const target = Number(gTarget);
    if (!gStart || !Number.isFinite(target) || target < 0) return;
    try {
      await createGoal.mutateAsync({ period: gPeriod, period_start: gStart, metric: gMetric, target });
      setGTarget("");
    } catch {
      /* surfaced via error */
    }
  }

  async function handleDeleteGoal(goal: SalesGoal) {
    const ok = await confirm({
      title: t("confirmDeleteTitle"),
      description: t("confirmDeleteBody"),
      confirmLabel: tCommon("delete"),
    });
    if (!ok) return;
    deleteGoalM.mutate(goal.id);
  }

  const funnelData = useMemo(
    () =>
      (summary?.lead_funnel ?? []).map((f) => ({
        stage: f.stage,
        label: tStages(f.stage),
        count: f.count,
        color: STAGE_COLORS[f.stage] ?? CHART_COLORS.dusk,
      })),
    [summary, tStages],
  );

  const cards = useMemo(() => {
    if (!summary) return [];
    const days = (n: number | null) => (n == null ? "—" : t("daysValue", { days: n }));
    return [
      { label: t("wonValue"), value: moneyFmt.format(summary.won_value_eur) },
      { label: t("wonCount"), value: intFmt.format(summary.won_count) },
      { label: t("winRate"), value: pctFmt(summary.win_rate) },
      { label: t("lostCount"), value: intFmt.format(summary.lost_count) },
      { label: t("avgDays"), value: days(summary.avg_days_to_close) },
      { label: t("medianDays"), value: days(summary.median_days_to_close) },
      { label: t("leadConversion"), value: pctFmt(summary.lead_conversion_rate) },
      { label: t("leadsLost"), value: intFmt.format(summary.leads_lost) },
    ];
  }, [summary, moneyFmt, intFmt, t, pctFmt]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
            {tab === "reports" ? tReports("title") : t("title")}
          </h1>
          <p className="text-sm text-muted-foreground">
            {tab === "reports" ? tReports("subtitle") : t("subtitle")}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Segmented
            value={tab}
            onChange={switchTab}
            options={[
              { value: "performance", label: tNav("performance") },
              { value: "reports", label: tNav("reports") },
            ]}
          />
          {tab === "performance" && (
            <Segmented
              value={period}
              onChange={setPeriod}
              options={PERIODS.map((p) => ({ value: p, label: t(`period.${p}`) }))}
            />
          )}
        </div>
      </div>

      {error && (
        <Notice>{error}</Notice>
      )}

      {tab === "reports" ? (
        <ReportsView />
      ) : (
        <>
      {/* KPI tiles */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {cards.map(({ label, value }) => (
          <Stat key={label} label={label} value={loading ? "—" : value} />
        ))}
      </div>

      <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
        {/* Leaderboard */}
        <Card>
          <CardHeader className="pb-2">
            <CardTitle>{t("leaderboard")}</CardTitle>
          </CardHeader>
          <CardContent>
            {!summary || summary.leaderboard.length === 0 ? (
              <p className="py-8 text-center text-sm text-muted-foreground">{t("noData")}</p>
            ) : (
              <ul className="space-y-2">
                {summary.leaderboard.map((row, i) => (
                  <li key={row.owner_id ?? `none-${i}`} className="flex items-center justify-between gap-3 text-sm">
                    <span className="flex min-w-0 items-center gap-2">
                      <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-muted text-xs font-semibold">
                        {i + 1}
                      </span>
                      <span className="truncate">{row.owner_name}</span>
                    </span>
                    <span className="flex shrink-0 items-center gap-2">
                      <span className="font-medium">{moneyFmt.format(row.won_value_eur)}</span>
                      <Badge variant="secondary">{t("dealsWon", { count: row.won_count })}</Badge>
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        {/* Lead funnel */}
        <Card>
          <CardHeader className="pb-2">
            <CardTitle>{t("funnel")}</CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            {funnelData.every((d) => d.count === 0) ? (
              <p className="grid h-full place-items-center text-xs text-muted-foreground">{t("noData")}</p>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart layout="vertical" data={funnelData} margin={{ top: 0, right: 8, left: 8, bottom: 0 }}>
                  <XAxis type="number" hide allowDecimals={false} />
                  <YAxis
                    type="category"
                    dataKey="label"
                    tick={{ fontSize: 13 }}
                    stroke="hsl(var(--muted-foreground))"
                    axisLine={false}
                    tickLine={false}
                    width={130}
                  />
                  <Tooltip content={<ChartTooltip valueFormatter={(n) => intFmt.format(n)} />} />
                  <Bar dataKey="count" radius={12} barSize={22}>
                    {funnelData.map((d, i) => (
                      <Cell key={i} fill={d.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Goals */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle>{t("goals")}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={handleCreateGoal} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5 lg:items-end">
            <div className="space-y-1">
              <Label htmlFor="g-metric">{t("metric")}</Label>
              <Select
                id="g-metric"
                value={gMetric}
                onChange={(e) => setGMetric(e.target.value as GoalMetric)}
              >
                <option value="revenue">{t("metricRevenue")}</option>
                <option value="deal_count">{t("metricDealCount")}</option>
              </Select>
            </div>
            <div className="space-y-1">
              <Label htmlFor="g-period">{t("goalPeriod")}</Label>
              <Select
                id="g-period"
                value={gPeriod}
                onChange={(e) => setGPeriod(e.target.value as GoalPeriod)}
              >
                {PERIODS.map((p) => (
                  <option key={p} value={p}>
                    {t(`period.${p}`)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1">
              <Label htmlFor="g-start">{t("periodStart")}</Label>
              <Input id="g-start" type="date" value={gStart} onChange={(e) => setGStart(e.target.value)} required />
            </div>
            <div className="space-y-1">
              <Label htmlFor="g-target">{t("target")}</Label>
              <Input
                id="g-target"
                type="number"
                min="0"
                step="any"
                value={gTarget}
                onChange={(e) => setGTarget(e.target.value)}
                placeholder={gMetric === "revenue" ? "10000" : "20"}
                required
              />
            </div>
            <Button type="submit" disabled={createGoal.isPending || !gTarget}>
              {t("addGoal")}
            </Button>
          </form>

          {goals.length === 0 ? (
            <p className="py-4 text-center text-sm text-muted-foreground">{t("noGoals")}</p>
          ) : (
            <ul className="space-y-3">
              {goals.map((goal) => {
                const pct = Math.min(goal.attainment_pct, 1);
                const reached = goal.attainment_pct >= 1;
                const fmt = goal.metric === "revenue" ? moneyFmt.format : (n: number) => intFmt.format(n);
                return (
                  <li key={goal.id} className="rounded-3xl bg-muted/60 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2 text-sm">
                        <Badge variant="secondary">
                          {goal.metric === "revenue" ? t("metricRevenue") : t("metricDealCount")}
                        </Badge>
                        <span className="text-muted-foreground">
                          {t(`period.${goal.period}`)} · {dayDate(goal.period_start).toLocaleDateString(locale)}
                        </span>
                      </div>
                      <div className="flex items-center gap-3 text-sm">
                        <span className="font-medium">
                          {fmt(goal.attainment)} / {fmt(goal.target)}
                        </span>
                        <Badge variant={reached ? "success" : "secondary"}>{pctFmt(goal.attainment_pct)}</Badge>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDeleteGoal(goal)}
                          disabled={deleteGoalM.isPending && deleteGoalM.variables === goal.id}
                          aria-label={tCommon("delete")}
                        >
                          {tCommon("delete")}
                        </Button>
                      </div>
                    </div>
                    <div className="mt-2 h-3 overflow-hidden rounded-full bg-muted">
                      <div
                        className={"h-full rounded-full " + (reached ? "bg-emerald-500" : "bg-primary")}
                        style={{ width: `${pct * 100}%` }}
                      />
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </CardContent>
      </Card>
        </>
      )}
    </div>
  );
}
