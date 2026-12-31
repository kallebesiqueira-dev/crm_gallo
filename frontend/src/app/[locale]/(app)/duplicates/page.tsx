"use client";

import { useEffect, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { GitMerge, Loader2 } from "lucide-react";
import { EmptyState } from "@/components/empty-state";
import { Segmented } from "@/components/ui/segmented";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useConfirm } from "@/components/confirm-dialog";
import {
  type DuplicateEntity,
  type DuplicateGroup,
  type DuplicateRecord,
} from "@/lib/api";
import { useDuplicates, useMergeDuplicates } from "@/lib/use-duplicates";

const ENTITY_TYPES: DuplicateEntity[] = ["lead", "customer", "company"];

const MATCH_VARIANT: Record<DuplicateGroup["match_type"], "default" | "secondary" | "outline"> = {
  email: "default",
  phone: "secondary",
  name: "outline",
};

export default function DuplicatesPage() {
  const t = useTranslations("duplicates");
  const tCommon = useTranslations("common");
  const locale = useLocale();
  const confirm = useConfirm();

  const [entityType, setEntityType] = useState<DuplicateEntity>("lead");
  const [survivors, setSurvivors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<string | null>(null);

  const groupKey = (g: DuplicateGroup) => `${g.match_type}:${g.key}`;

  const duplicatesQuery = useDuplicates(entityType);
  const groups = duplicatesQuery.data?.groups ?? [];
  const mergeM = useMergeDuplicates();

  const loading = duplicatesQuery.isLoading;
  const error =
    (mergeM.isError && (mergeM.error as Error).message) ||
    (duplicatesQuery.isError && (duplicatesQuery.error as Error).message) ||
    null;

  // Re-seed the per-group survivor selection (oldest record by default) and
  // clear the notice whenever the candidate set changes (new tab / post-merge).
  useEffect(() => {
    const defaults: Record<string, string> = {};
    for (const g of duplicatesQuery.data?.groups ?? []) {
      defaults[`${g.match_type}:${g.key}`] = g.records[0]?.id;
    }
    setSurvivors(defaults);
    setNotice(null);
  }, [duplicatesQuery.data]);

  async function handleMerge(group: DuplicateGroup) {
    const survivorId = survivors[groupKey(group)];
    if (!survivorId) return;
    const loserIds = group.records.map((r) => r.id).filter((id) => id !== survivorId);
    if (loserIds.length === 0) return;

    const ok = await confirm({
      title: t("confirmTitle"),
      description: t("confirmBody", { count: loserIds.length }),
      confirmLabel: t("merge"),
    });
    if (!ok) return;

    try {
      const res = await mergeM.mutateAsync({
        entity_type: entityType,
        survivor_id: survivorId,
        loser_ids: loserIds,
      });
      setNotice(t("merged", { count: res.merged_count }));
    } catch {
      /* surfaced via error */
    }
  }

  function recordLine(r: DuplicateRecord): string {
    const bits = [r.email, r.phone].filter(Boolean);
    return bits.length ? bits.join(" · ") : "—";
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{t("title")}</h1>
        <p className="text-sm text-muted-foreground">{t("subtitle")}</p>
      </div>

      <Segmented
        label={t("title")}
        value={entityType}
        onChange={setEntityType}
        options={ENTITY_TYPES.map((et) => ({ value: et, label: t(`entity.${et}`) }))}
      />

      {error && (
        <Notice>{error}</Notice>
      )}
      {notice && (
        <Notice tone="success">{notice}</Notice>
      )}

      {loading ? (
        <div className="flex justify-center p-10 text-muted-foreground">
          <Loader2 className="h-5 w-5 animate-spin" />
        </div>
      ) : groups.length === 0 ? (
        <Card>
          <EmptyState icon={GitMerge} title={t("empty")} />
        </Card>
      ) : (
        <div className="space-y-3">
          {groups.map((group) => {
            const key = groupKey(group);
            const survivorId = survivors[key];
            const merging = mergeM.isPending && mergeM.variables?.survivor_id === survivorId;
            return (
              <Card key={key} className="p-5">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Badge variant={MATCH_VARIANT[group.match_type]}>
                      {t(`match.${group.match_type}`)}
                    </Badge>
                    <span className="text-sm font-medium">{group.key}</span>
                    <span className="text-xs text-muted-foreground">
                      {t("recordCount", { count: group.records.length })}
                    </span>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    onClick={() => handleMerge(group)}
                    disabled={merging || !survivorId}
                  >
                    {merging ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <GitMerge className="h-4 w-4" />
                    )}
                    {t("merge")}
                  </Button>
                </div>

                <p className="mb-2 text-xs text-muted-foreground">{t("pickSurvivor")}</p>
                <ul className="divide-y overflow-hidden rounded-2xl border">
                  {group.records.map((r) => (
                    <li key={r.id} className="flex items-center gap-3 px-4 py-3">
                      <input
                        type="radio"
                        name={key}
                        aria-label={t("keep")}
                        checked={survivorId === r.id}
                        onChange={() => setSurvivors((p) => ({ ...p, [key]: r.id }))}
                      />
                      <div className="min-w-0 flex-1">
                        <div className="truncate text-sm font-medium">{r.label}</div>
                        <div className="truncate text-xs text-muted-foreground">
                          {recordLine(r)}
                        </div>
                      </div>
                      <div className="hidden text-xs text-muted-foreground sm:block">
                        {new Date(r.created_at).toLocaleDateString(locale)}
                      </div>
                      {survivorId === r.id && <Badge variant="success">{t("survivor")}</Badge>}
                    </li>
                  ))}
                </ul>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
