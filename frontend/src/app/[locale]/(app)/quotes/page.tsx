"use client";

import { useMemo } from "react";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { FileText, Loader2, Plus } from "lucide-react";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/empty-state";
import { useQuotesInfinite } from "@/lib/use-quotes";
import { money } from "@/lib/utils";
import { STATUS_VARIANT } from "./status";

export default function QuotesPage() {
  const t = useTranslations("quotes");
  const tCommon = useTranslations("common");
  const locale = useLocale();

  const quotesQuery = useQuotesInfinite();
  const quotes = useMemo(
    () => quotesQuery.data?.pages.flatMap((p) => p.items),
    [quotesQuery.data],
  );
  const error = quotesQuery.isError ? (quotesQuery.error as Error).message : null;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{t("title")}</h1>
        <Button asChild>
          <Link href={`/${locale}/quotes/new`}>
            <Plus className="h-4 w-4" />
            {t("new")}
          </Link>
        </Button>
      </div>

      {error && (
        <Notice>{error}</Notice>
      )}

      <Card>
        <CardContent className="overflow-hidden rounded-[1.75rem] p-0">
          {quotesQuery.isLoading ? (
            <div className="grid place-items-center py-10">
              <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
            </div>
          ) : !quotes || quotes.length === 0 ? (
            error ? null : (
              <EmptyState
                icon={FileText}
                title={t("empty")}
                actionLabel={t("new")}
                actionHref={`/${locale}/quotes/new`}
              />
            )
          ) : (
            <ul className="divide-y">
              {quotes.map((q) => (
                <li key={q.id}>
                  <Link
                    href={`/${locale}/quotes/${q.id}`}
                    className="flex items-center gap-3 px-4 py-4 outline-none transition-colors hover:bg-accent/40 focus-visible:bg-accent sm:px-6"
                  >
                    <span className="hidden h-11 w-11 shrink-0 place-items-center rounded-full bg-muted text-primary sm:grid">
                      <FileText className="h-5 w-5" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="truncate font-medium">{q.title}</div>
                      <div className="text-xs text-muted-foreground">
                        {q.number} · {t("version", { n: q.version })}
                      </div>
                    </div>
                    <div className="font-medium tabular-nums">
                      {money(q.total, q.currency, locale)}
                    </div>
                    <Badge variant={STATUS_VARIANT[q.status]}>{t(`statuses.${q.status}`)}</Badge>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {quotesQuery.hasNextPage && (
        <div className="flex justify-center">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => quotesQuery.fetchNextPage()}
            disabled={quotesQuery.isFetchingNextPage}
          >
            {quotesQuery.isFetchingNextPage ? tCommon("loading") : tCommon("loadMore")}
          </Button>
        </div>
      )}
    </div>
  );
}
