"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Loader2, ScrollText } from "lucide-react";
import { EmptyState } from "@/components/empty-state";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import { api, type AuditEntry } from "@/lib/api";
import { getToken } from "@/lib/auth";
import { dateTime } from "@/lib/utils";

/**
 * Admin / manager audit log browser.
 *
 * The backend enforces the role check (admin or manager only); the
 * page itself isn't hidden from the sidebar for other roles in v1
 * — a sales_agent landing here gets a 403 from the API and we
 * surface a friendly notice. Could add nav gating later.
 *
 * Filters (applied on submit, not live) feed the query key; pagination
 * is simple limit/offset with prev/next. Cursor paging is a P2 nicety —
 * the audit ledger isn't write-heavy enough for offset drift to matter.
 */
const PAGE_SIZE = 50;
const VERBS = ["create", "update", "delete", "restore", "convert", "score", "send", "accept", "decline", "sign", "login"];
const ENTITIES = ["lead", "customer", "company", "deal", "task", "quote", "contract", "product", "note", "team", "user"];

type AppliedFilters = { action: string; entityType: string; since: string; until: string };

export default function AuditPage() {
  const t = useTranslations("audit");
  const locale = useLocale();
  // "quote.soft_delete" reads as "Deleted" on a "Quote".
  const verb = (action: string) => {
    const slug = action.split(".").at(-1)!.replace("soft_", "").replace("hard_", "").replace("pdf_generated", "pdf");
    return t.has(`verbs.${slug}`) ? t(`verbs.${slug}`) : t("verbs.other");
  };
  const entity = (type: string) => (t.has(`entities.${type}`) ? t(`entities.${type}`) : t("entities.other"));

  // Input state (edited freely); committed to `applied` only on submit.
  const [action, setAction] = useState("");
  const [entityType, setEntityType] = useState("");
  const [since, setSince] = useState("");
  const [until, setUntil] = useState("");

  const [applied, setApplied] = useState<AppliedFilters>({
    action: "",
    entityType: "",
    since: "",
    until: "",
  });
  const [offset, setOffset] = useState(0);

  const auditQuery = useQuery<AuditEntry[]>({
    queryKey: ["audit", applied, offset],
    enabled: !!getToken(),
    placeholderData: keepPreviousData,
    queryFn: () =>
      api.listAudit({
        action: applied.action || undefined,
        entity_type: applied.entityType || undefined,
        since: applied.since ? new Date(applied.since).toISOString() : undefined,
        until: applied.until ? new Date(applied.until + "T23:59:59").toISOString() : undefined,
        limit: PAGE_SIZE,
        offset,
      }),
  });
  const entries = auditQuery.data;
  const busy = auditQuery.isFetching;
  const error = auditQuery.isError ? (auditQuery.error as Error).message : null;

  function applyFilters(e: React.FormEvent) {
    e.preventDefault();
    setOffset(0);
    setApplied({ action, entityType, since, until });
  }

  return (
    <div className="space-y-4">
      {/* Page header outside the card — same pattern as the other screens. */}
      <div>
        <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{t("title")}</h1>
        <p className="mt-1 text-sm text-muted-foreground">{t("subtitle")}</p>
      </div>

      <Card>
        <CardContent className="space-y-4 pt-6">
          <form onSubmit={applyFilters} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <div className="space-y-1.5">
              <Label htmlFor="action">{t("filterAction")}</Label>
              <Select id="action" value={action} onChange={(e) => setAction(e.target.value)}>
                <option value="">{t("all")}</option>
                {VERBS.map((v) => (
                  <option key={v} value={v}>
                    {t(`verbs.${v}`)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="entity">{t("filterEntity")}</Label>
              <Select id="entity" value={entityType} onChange={(e) => setEntityType(e.target.value)}>
                <option value="">{t("all")}</option>
                {ENTITIES.map((e) => (
                  <option key={e} value={e}>
                    {t(`entities.${e}`)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="since">{t("filterSince")}</Label>
              <Input
                id="since"
                type="date"
                                value={since}
                onChange={(e) => setSince(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="until">{t("filterUntil")}</Label>
              <Input
                id="until"
                type="date"
                                value={until}
                onChange={(e) => setUntil(e.target.value)}
              />
            </div>
            <div className="flex items-end">
              <Button type="submit" disabled={busy} className="w-full">
                {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : t("apply")}
              </Button>
            </div>
          </form>

          {error && (
            <Notice>{error}</Notice>
          )}

          {entries === undefined ? (
            <div className="grid place-items-center py-10">
              <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
            </div>
          ) : entries.length === 0 ? (
            <EmptyState icon={ScrollText} title={t("noResults")} />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="border-b text-left text-sm font-medium text-muted-foreground">
                  <tr>
                    <th className="py-3 pr-4">{t("colWhen")}</th>
                    <th className="hidden py-3 pr-4 sm:table-cell">{t("colActor")}</th>
                    <th className="py-3 pr-4">{t("colAction")}</th>
                    <th className="py-3 pr-4">{t("colEntity")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60">
                  {entries.map((e) => (
                    <tr key={e.id} className="align-top">
                      <td className="py-3 pr-4 sm:whitespace-nowrap text-muted-foreground">
                        {dateTime(e.created_at, locale)}
                      </td>
                      <td className="hidden py-3 pr-4 sm:table-cell">
                        {e.actor_name ? (
                          <div className="min-w-0">
                            <div className="max-w-[16rem] truncate font-medium">{e.actor_name}</div>
                            <div className="max-w-[16rem] truncate text-xs text-muted-foreground">
                              {e.actor_email}
                            </div>
                          </div>
                        ) : (
                          <span className="text-xs text-muted-foreground">
                            {t("system")}
                          </span>
                        )}
                      </td>
                      <td className="py-3 pr-4">
                        <Badge variant="secondary">{verb(e.action)}</Badge>
                        <span className="mt-0.5 block truncate text-xs text-muted-foreground sm:hidden">
                          {e.actor_name ?? t("system")}
                        </span>
                      </td>
                      <td className="py-3 pr-4">
                        {entity(e.entity_type)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
            <span>
              {t("showingRange", {
                from: offset + 1,
                to: offset + (entries?.length ?? 0),
              })}
            </span>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={offset === 0 || busy}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                {t("prev")}
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={busy || (entries?.length ?? 0) < PAGE_SIZE}
                onClick={() => setOffset(offset + PAGE_SIZE)}
              >
                {t("next")}
                <ChevronRight className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
