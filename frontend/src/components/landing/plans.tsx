"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { ArrowUpRight, Plus } from "lucide-react";
import { SearchParamWatcher } from "@/components/search-param-watcher";
import { api, type BillingCycle, type PlanId, type PlanOut } from "@/lib/api";
import { getToken } from "@/lib/auth";
import { createPublicCheckoutSession } from "@/lib/public-api";
import { cn, numberLocale } from "@/lib/utils";

// Mirror of backend/app/billing/catalog.py, so prices show even when the API
// is unreachable. When it answers, its data wins.
const FALLBACK_PLANS: PlanOut[] = [
  {
    id: "free",
    name: "Free",
    tagline: "Get started and validate with your team.",
    monthly_eur: 0,
    yearly_eur_per_user: 0,
    yearly_total_eur: 0,
    seat_limit: 2,
    ai_credits: 50,
    features: ["Up to 2 users", "Basic CRM", "Leads", "Pipeline", "Limited AI — 50 credits"],
    highlighted: false,
    requires_payment: false,
    trial_days: 0,
  },
  {
    id: "standard",
    name: "Standard",
    tagline: "For growing sales teams.",
    monthly_eur: 19,
    yearly_eur_per_user: 15.2,
    yearly_total_eur: 182.4,
    seat_limit: 10,
    ai_credits: 500,
    // Keep in sync with backend/app/billing/catalog.py (the source of truth
    // the /plans API serves) so this offline fallback matches production.
    features: ["Up to 10 users", "PDF proposals", "Reports", "Advanced dashboard", "AI — 500 credits"],
    highlighted: true,
    requires_payment: true,
    trial_days: 0,
  },
  {
    id: "business",
    name: "Business",
    tagline: "For teams closing deals end-to-end.",
    monthly_eur: 39,
    yearly_eur_per_user: 31.2,
    yearly_total_eur: 374.4,
    seat_limit: null,
    ai_credits: 2000,
    features: [
      "Everything in Standard",
      "E-signature",
      "Permissions",
      "Teams",
      "Basic automations",
      "Multiple pipelines",
      "AI — 2,000 credits",
    ],
    highlighted: false,
    requires_payment: true,
    trial_days: 0,
  },
  {
    id: "premium",
    name: "Premium",
    tagline: "For teams that scale with automation.",
    monthly_eur: 59,
    yearly_eur_per_user: 47.2,
    yearly_total_eur: 566.4,
    seat_limit: null,
    ai_credits: null,
    features: [
      "Everything in Business",
      "WhatsApp",
      "API",
      "Webhooks",
      "Unlimited automations",
      "Unlimited AI",
      "Priority support",
      "Dedicated account manager",
    ],
    highlighted: false,
    requires_payment: true,
    trial_days: 14,
  },
];

const LEAD_FEATURES = 3;

function usePlans() {
  const [plans, setPlans] = useState<PlanOut[]>(FALLBACK_PLANS);
  useEffect(() => {
    api
      .plans()
      .then((p) => p.length && setPlans(p))
      .catch(() => {});
  }, []);
  return plans;
}

export function Plans() {
  const t = useTranslations("pricing");
  const tLanding = useTranslations("landing");
  const locale = useLocale();
  const router = useRouter();
  const plans = usePlans();
  const [cycle, setCycle] = useState<BillingCycle>("monthly");
  const [busy, setBusy] = useState<PlanId | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [stripe, setStripe] = useState<string | null>(null);
  const banner = problem ?? (stripe === "cancel" ? t("checkoutCanceled") : null);

  // Whole prices stay clean ("€19"); per-user yearly prices keep their cents.
  const money = (n: number) =>
    new Intl.NumberFormat(numberLocale(locale), {
      style: "currency",
      currency: "EUR",
      minimumFractionDigits: Number.isInteger(n) ? 0 : 2,
      maximumFractionDigits: 2,
    }).format(n);

  async function choose(plan: PlanOut) {
    if (!plan.requires_payment) {
      router.push(`/${locale}/register?plan=${plan.id}`);
      return;
    }
    setBusy(plan.id);
    setProblem(null);
    const token = getToken();
    if (token) {
      try {
        const { url } = await api.checkout(token, plan.id, cycle);
        window.location.assign(url);
      } catch (e) {
        const message = e instanceof Error ? e.message : "";
        setProblem(
          /503|not configured/i.test(message) || !message ? t("stripeNotConfigured") : message,
        );
        setBusy(null);
      }
      return;
    }
    // Visitors: a hosted link when there is one, then a session created by the
    // API, then plain sign-up, so the button always leads somewhere.
    const hosted = process.env.NEXT_PUBLIC_STRIPE_CHECKOUT_URL;
    if (hosted) {
      window.location.assign(hosted);
      return;
    }
    try {
      window.location.assign(await createPublicCheckoutSession(plan.id, cycle));
    } catch {
      setBusy(null);
      router.push(`/${locale}/register?plan=${plan.id}&cycle=${cycle}`);
    }
  }

  return (
    <div>
      <Suspense fallback={null}>
        <SearchParamWatcher name="stripe" onValue={setStripe} />
      </Suspense>
      <div className="flex flex-wrap items-end justify-between gap-6">
        <h2 className="max-w-2xl text-balance font-display text-5xl font-semibold leading-[0.95] tracking-tighter sm:text-7xl">
          {tLanding("plansTitle")}
        </h2>
        <div className="flex rounded-full bg-ink p-1.5 text-sm font-medium text-cream">
          {(["monthly", "yearly"] as const).map((c) => (
            <button
              key={c}
              type="button"
              aria-pressed={cycle === c}
              onClick={() => setCycle(c)}
              className={cn(
                "rounded-full px-5 py-2.5 outline-none transition-colors duration-300 focus-visible:ring-2 focus-visible:ring-sun",
                cycle === c && "bg-cream text-ink",
              )}
            >
              {t(c)}
              {c === "yearly" && <span className="ml-1.5 opacity-70">−20%</span>}
            </button>
          ))}
        </div>
      </div>

      {banner && (
        <p role="status" className="mt-6 rounded-2xl bg-ink px-5 py-3 text-sm text-cream">
          {banner}
        </p>
      )}

      <div className="mt-10 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {plans.map((plan) => {
          const features = t.raw(`plans.${plan.id}.features`) as string[];
          const price = cycle === "yearly" ? plan.yearly_eur_per_user : plan.monthly_eur;
          return (
            <article
              key={plan.id}
              data-tilt="4"
              className={cn(
                "magic flex flex-col rounded-[2.25rem] p-7",
                plan.highlighted ? "magic-ink bg-ink text-cream" : "bg-white text-ink",
              )}
            >
              <div className="flex min-h-7 items-center justify-between gap-2">
                <h3 className="font-display text-xl font-semibold tracking-tight">
                  {t(`plans.${plan.id}.name`)}
                </h3>
                {(plan.highlighted || plan.trial_days > 0) && (
                  <span className="rounded-full bg-sun px-3 py-1 text-xs font-semibold text-ink">
                    {plan.highlighted ? t("mostPopular") : t("trialBadge", { days: plan.trial_days })}
                  </span>
                )}
              </div>
              <p className="mt-10 font-display text-6xl font-bold tracking-tighter [word-spacing:-0.2em]">{money(price)}</p>
              <p className="mt-1 min-h-10 text-sm opacity-75">
                {plan.requires_payment
                  ? `${t("perUserPerMonth")}${
                      cycle === "yearly"
                        ? ` · ${t("billedYearly", { total: money(plan.yearly_total_eur) })}`
                        : ""
                    }`
                  : t("freeCtaSubtext")}
              </p>
              <ul className="mt-6 space-y-2 text-base">
                {features.slice(0, LEAD_FEATURES).map((f) => (
                  <li key={f}>{f}</li>
                ))}
              </ul>
              <details className="group mt-3">
                <summary className="flex cursor-pointer list-none items-center gap-1.5 rounded-lg text-sm font-medium outline-none focus-visible:ring-2 focus-visible:ring-sun [&::-webkit-details-marker]:hidden">
                  <Plus className="h-4 w-4 transition-transform duration-300 group-open:rotate-45" aria-hidden />
                  {tLanding("plansMore")}
                </summary>
                <ul className="mt-2 space-y-2 text-base">
                  {features.slice(LEAD_FEATURES).map((f) => (
                    <li key={f}>{f}</li>
                  ))}
                </ul>
              </details>
              <div className="mt-auto pt-8">
                <button
                  type="button"
                  disabled={busy !== null}
                  onClick={() => choose(plan)}
                  className={cn(
                    "group/b flex w-full items-center justify-between rounded-full py-1.5 pl-6 pr-1.5 font-medium outline-none transition-transform hover:scale-[1.02] focus-visible:ring-4 focus-visible:ring-sun disabled:opacity-60",
                    plan.highlighted ? "bg-coral text-ink" : "bg-ink text-cream",
                  )}
                >
                  {busy === plan.id
                    ? t("redirecting")
                    : plan.requires_payment
                      ? t("choose")
                      : t("startFree")}
                  <span
                    className={cn(
                      "grid h-10 w-10 place-items-center rounded-full transition-transform duration-500 group-hover/b:rotate-45",
                      plan.highlighted ? "bg-ink text-cream" : "bg-cream text-ink",
                    )}
                  >
                    <ArrowUpRight className="h-4 w-4" aria-hidden />
                  </span>
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}

const QUESTIONS = ["1", "4", "5", "7"] as const;

export function Faq() {
  const t = useTranslations("pricing");
  return (
    <div className="grid gap-x-4 gap-y-3 lg:grid-cols-2">
      {QUESTIONS.map((q) => (
        <details key={q} className="group magic h-fit rounded-[1.75rem] bg-white px-6 py-5">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-4 rounded-xl text-lg font-medium outline-none focus-visible:ring-2 focus-visible:ring-sun [&::-webkit-details-marker]:hidden">
            {t(`faq.${q}.q`)}
            <Plus className="h-5 w-5 shrink-0 transition-transform duration-300 group-open:rotate-45" aria-hidden />
          </summary>
          <p className="mt-3 max-w-prose text-base text-ink/75">{t(`faq.${q}.a`)}</p>
        </details>
      ))}
    </div>
  );
}
