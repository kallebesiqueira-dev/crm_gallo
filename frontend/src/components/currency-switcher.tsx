"use client";

import { useTranslations } from "next-intl";
import { Coins } from "lucide-react";
import { useCurrency, CURRENCIES } from "@/components/currency-provider";

/**
 * Compact display-currency picker for the top bar (EUR/CHF/USD/GBP). Changing
 * it converts the dashboard's money headlines client-side and persists the
 * choice on the user (see CurrencyProvider).
 */
export function CurrencySwitcher() {
  const t = useTranslations("common");
  const { currency, setCurrency } = useCurrency();
  return (
    <div className="relative inline-flex items-center text-muted-foreground transition hover:text-foreground">
      <Coins className="pointer-events-none absolute left-3.5 h-4 w-4" />
      <select
        aria-label={t("displayCurrency")}
        title={t("displayCurrency")}
        value={currency}
        onChange={(e) => setCurrency(e.target.value as typeof currency)}
        className="h-10 cursor-pointer rounded-full border border-input bg-card pl-10 pr-9 text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        {CURRENCIES.map((c) => (
          <option key={c} value={c}>
            {c}
          </option>
        ))}
      </select>
    </div>
  );
}
