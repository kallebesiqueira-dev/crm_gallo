"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { useQueryClient } from "@tanstack/react-query";
import { Building2, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { useConfirm } from "@/components/confirm-dialog";
import { TagChipList } from "@/components/entity-tags";
import { BulkTagBar } from "@/components/bulk-tag-bar";
import { SegmentBar } from "@/components/segment-bar";
import { DataTable, type Column } from "@/components/ui/data-table";
import { EmptyState } from "@/components/empty-state";
import { type Company } from "@/lib/api";
import {
  companiesKeys,
  useCompaniesInfinite,
  useCompanyTags,
  useDeleteCompany,
} from "@/lib/use-companies";

export default function CompaniesPage() {
  const t = useTranslations("companies");
  const tCommon = useTranslations("common");
  const tTags = useTranslations("tags");
  const locale = useLocale();
  const confirm = useConfirm();
  const qc = useQueryClient();

  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [selected, setSelected] = useState<Set<string>>(new Set());

  useEffect(() => {
    const handle = setTimeout(() => setDebouncedQ(q), 200);
    return () => clearTimeout(handle);
  }, [q]);

  const companiesQuery = useCompaniesInfinite(debouncedQ);
  const items = useMemo(
    () => companiesQuery.data?.pages.flatMap((p) => p.items) ?? [],
    [companiesQuery.data],
  );
  const ids = useMemo(() => items.map((c) => c.id), [items]);
  const tagsQuery = useCompanyTags(ids);
  const tagMap = tagsQuery.data ?? {};

  const deleteCompany = useDeleteCompany();
  const error =
    (companiesQuery.isError && (companiesQuery.error as Error).message) ||
    (deleteCompany.isError && (deleteCompany.error as Error).message) ||
    null;

  useEffect(() => {
    setSelected(new Set());
  }, [debouncedQ]);

  function toggleRow(id: string) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function toggleAll() {
    setSelected((prev) =>
      prev.size === items.length ? new Set() : new Set(items.map((c) => c.id)),
    );
  }

  async function handleDelete(company: Company) {
    const ok = await confirm({
      title: tCommon("confirmDelete"),
      tone: "danger",
      confirmLabel: tCommon("delete"),
    });
    if (!ok) return;
    try {
      await deleteCompany.mutateAsync(company.id);
    } catch {
      /* surfaced via deleteCompany.isError */
    }
  }

  const columns: Column<Company>[] = [
    {
      id: "name",
      header: t("name"),
      sortValue: (c) => c.name.toLowerCase(),
      cell: (c) => (
        <>
          <Link href={`/${locale}/companies/${c.id}`} className="font-medium text-primary hover:underline">
            {c.name}
          </Link>
          {c.website && (
            <div className="text-xs text-muted-foreground">{c.website.replace(/^https?:\/\//, "")}</div>
          )}
        </>
      ),
    },
    { id: "industry", phone: true, header: t("industry"), sortValue: (c) => c.industry, cell: (c) => c.industry ?? "—" },
    { id: "country", phone: true, header: t("country"), sortValue: (c) => c.country, cell: (c) => c.country ?? "—" },
    { id: "tags", header: tTags("title"), cell: (c) => <TagChipList tags={tagMap[c.id] ?? []} /> },
    {
      id: "created",
      header: t("created"),
      sortValue: (c) => c.created_at,
      cell: (c) => (
        <span className="text-muted-foreground">{new Date(c.created_at).toLocaleDateString(locale)}</span>
      ),
    },
    {
      id: "actions",
      header: tCommon("actions"),
      align: "right",
      cell: (c) => (
        <div className="flex items-center justify-end gap-1">
          <Button asChild variant="ghost" size="icon" aria-label={tCommon("edit")}>
            <Link href={`/${locale}/companies/${c.id}/edit`}>
              <Pencil className="h-4 w-4" />
            </Link>
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label={tCommon("delete")}
            onClick={() => handleDelete(c)}
            className="text-muted-foreground hover:text-destructive"
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{t("title")}</h1>
        <Button asChild>
          <Link href={`/${locale}/companies/new`}>
            <Plus className="h-4 w-4" />
            {t("new")}
          </Link>
        </Button>
      </div>

      <div className="relative max-w-md">
        <Search className="absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={t("search")}
          className="rounded-full border-transparent pl-11"
        />
      </div>

      <SegmentBar
        entityType="company"
        currentFilters={{ q }}
        onApply={(f) => setQ(typeof f.q === "string" ? f.q : "")}
      />

      {selected.size > 0 && (
        <BulkTagBar
          entityType="company"
          selectedIds={Array.from(selected)}
          onApplied={() => qc.invalidateQueries({ queryKey: companiesKeys.all })}
          onClear={() => setSelected(new Set())}
        />
      )}

      {error && (
        <Notice>{error}</Notice>
      )}

      <Card className="overflow-hidden">
        <DataTable<Company>
          columns={columns}
          rows={items}
          getRowId={(c) => c.id}
          loading={companiesQuery.isLoading}
          empty={
            <EmptyState
              icon={Building2}
              title={t("empty")}
              actionLabel={t("new")}
              actionHref={`/${locale}/companies/new`}
            />
          }
          selectedIds={selected}
          onToggleRow={toggleRow}
          onToggleAll={toggleAll}
          selectAllLabel={tCommon("selectAll")}
          selectRowLabel={tCommon("select")}
        />
      </Card>

      {companiesQuery.hasNextPage && (
        <div className="flex justify-center">
          <Button
            type="button"
            variant="outline"
            onClick={() => companiesQuery.fetchNextPage()}
            disabled={companiesQuery.isFetchingNextPage}
          >
            {companiesQuery.isFetchingNextPage ? tCommon("loading") : tCommon("loadMore")}
          </Button>
        </div>
      )}
    </div>
  );
}
