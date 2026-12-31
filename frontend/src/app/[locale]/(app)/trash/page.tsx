"use client";

import { useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Loader2, RotateCcw, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/empty-state";
import { Segmented } from "@/components/ui/segmented";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useConfirm } from "@/components/confirm-dialog";
import { type TrashItem } from "@/lib/api";
import {
  useEmptyTrash,
  useHardDelete,
  useRestoreFromTrash,
  useTrashCounts,
  useTrashInfinite,
} from "@/lib/use-trash";
import { cn, dateTime } from "@/lib/utils";

type Tab = "all" | TrashItem["entity_type"];

const TABS: Tab[] = ["all", "lead", "customer", "deal", "task"];

export default function TrashPage() {
  const t = useTranslations("trash");
  const tCommon = useTranslations("common");
  const locale = useLocale();
  const confirm = useConfirm();
  const [tab, setTab] = useState<Tab>("all");

  const trashQuery = useTrashInfinite();
  const items = useMemo(
    () => trashQuery.data?.pages.flatMap((p) => p.items) ?? [],
    [trashQuery.data],
  );
  const counts = useTrashCounts().data ?? null;
  const restore = useRestoreFromTrash();
  const hardDeleteM = useHardDelete();
  const emptyTrash = useEmptyTrash();

  const loading = trashQuery.isLoading;
  const mutationError = [restore, hardDeleteM, emptyTrash].find((m) => m.isError)?.error;
  const error = mutationError
    ? (mutationError as Error).message
    : trashQuery.isError
    ? (trashQuery.error as Error).message
    : null;

  const filtered = tab === "all" ? items : items.filter((i) => i.entity_type === tab);

  async function onHardDelete(item: TrashItem) {
    const ok = await confirm({
      title: t("confirmHardDelete"),
      tone: "danger",
      confirmLabel: t("hardDelete"),
    });
    if (!ok) return;
    hardDeleteM.mutate({ type: item.entity_type, id: item.id });
  }

  async function emptyAll() {
    if (totalCount === 0) return;
    const ok = await confirm({
      title: t("confirmEmpty"),
      tone: "danger",
      confirmLabel: t("emptyAll"),
    });
    if (!ok) return;
    emptyTrash.mutate();
  }

  const totalCount = counts
    ? counts.lead + counts.customer + counts.deal + counts.task
    : items.length;
  const tabCount = (kt: Tab): number =>
    kt === "all"
      ? totalCount
      : counts
      ? counts[kt]
      : items.filter((i) => i.entity_type === kt).length;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{t("title")}</h1>
          <p className="text-sm text-muted-foreground">{t("subtitle")}</p>
        </div>
        <Button
          variant="outline"
          onClick={emptyAll}
          disabled={totalCount === 0 || emptyTrash.isPending}
          className="shrink-0 text-destructive"
        >
          <Trash2 className="h-4 w-4" />
          {t("emptyAll")}
        </Button>
      </div>

      {error && (
        <Notice>{error}</Notice>
      )}

      <Segmented
        label={t("title")}
        value={tab}
        onChange={setTab}
        options={TABS.map((kt) => ({ value: kt, label: t(`tabs.${kt}`), count: tabCount(kt) }))}
      />

      <Card className="overflow-hidden">
        {loading ? (
          <ul className="divide-y">
            {Array.from({ length: 6 }).map((_, i) => (
              <li key={i} className="flex flex-wrap items-center gap-x-3 gap-y-2 px-4 py-3">
                <Skeleton className="h-5 w-16 shrink-0 rounded" />
                <div className="min-w-0 flex-1 basis-40 space-y-1.5">
                  <Skeleton className="h-4 w-40" />
                  <Skeleton className="h-3 w-28" />
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <Skeleton className="h-8 w-20" />
                  <Skeleton className="h-8 w-20" />
                </div>
              </li>
            ))}
          </ul>
        ) : filtered.length === 0 ? (
          <EmptyState icon={Trash2} title={t("empty")} />
        ) : (
          <ul className="divide-y">
            {filtered.map((item) => (
              <li
                key={`${item.entity_type}-${item.id}`}
                className="flex flex-wrap items-center gap-x-3 gap-y-2 px-4 py-3 hover:bg-muted/30"
              >
                <Badge variant="secondary">{t(`tabs.${item.entity_type}`)}</Badge>
                <div className="min-w-0 flex-1 basis-40">
                  <div className="truncate text-sm font-medium">{item.title}</div>
                  <div className="text-xs text-muted-foreground">
                    {t("deletedAt")}: {dateTime(item.deleted_at, locale)}
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => restore.mutate({ type: item.entity_type, id: item.id })}
                  >
                    <RotateCcw className="h-4 w-4" />
                    {t("restore")}
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="text-destructive"
                    onClick={() => onHardDelete(item)}
                  >
                    <Trash2 className="h-4 w-4" />
                    <span className="sr-only sm:not-sr-only">{t("hardDelete")}</span>
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {trashQuery.hasNextPage && tab === "all" && (
        <div className="flex justify-center">
          <Button
            type="button"
            variant="outline"
            onClick={() => trashQuery.fetchNextPage()}
            disabled={trashQuery.isFetchingNextPage}
          >
            {trashQuery.isFetchingNextPage ? <Loader2 className="h-4 w-4 animate-spin" /> : tCommon("loadMore")}
          </Button>
        </div>
      )}
    </div>
  );
}
