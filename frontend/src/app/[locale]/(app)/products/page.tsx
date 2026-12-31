"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { Package, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { useConfirm } from "@/components/confirm-dialog";
import { Badge } from "@/components/ui/badge";
import { DataTable, type Column } from "@/components/ui/data-table";
import { EmptyState } from "@/components/empty-state";
import { type Product } from "@/lib/api";
import { useDeleteProduct, useProductsInfinite } from "@/lib/use-products";

export default function ProductsPage() {
  const t = useTranslations("products");
  const tCommon = useTranslations("common");
  const locale = useLocale();
  const confirm = useConfirm();

  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");

  useEffect(() => {
    const handle = setTimeout(() => setDebouncedQ(q), 200);
    return () => clearTimeout(handle);
  }, [q]);

  const productsQuery = useProductsInfinite(debouncedQ);
  const items = useMemo(
    () => productsQuery.data?.pages.flatMap((p) => p.items) ?? [],
    [productsQuery.data],
  );

  const deleteProduct = useDeleteProduct();
  const error =
    (productsQuery.isError && (productsQuery.error as Error).message) ||
    (deleteProduct.isError && (deleteProduct.error as Error).message) ||
    null;

  async function handleDelete(product: Product) {
    const ok = await confirm({
      title: tCommon("confirmDelete"),
      tone: "danger",
      confirmLabel: tCommon("delete"),
    });
    if (!ok) return;
    try {
      await deleteProduct.mutateAsync(product.id);
    } catch {
      /* surfaced via deleteProduct.isError */
    }
  }

  function fmtPrice(p: Product) {
    if (p.price == null || p.price === "") return "—";
    const n = Number(p.price);
    if (Number.isNaN(n)) return p.price;
    try {
      return new Intl.NumberFormat(locale, { style: "currency", currency: p.currency || "EUR" }).format(n);
    } catch {
      return `${p.currency} ${n.toFixed(2)}`;
    }
  }

  const loading = productsQuery.isLoading;

  const columns: Column<Product>[] = [
    {
      id: "name",
      header: t("name"),
      sortValue: (p) => p.name.toLowerCase(),
      cell: (p) => (
        <>
          <Link href={`/${locale}/products/${p.id}/edit`} className="font-medium text-primary hover:underline">
            {p.name}
          </Link>
          {p.unit && <div className="text-xs text-muted-foreground">/ {p.unit}</div>}
        </>
      ),
    },
    { id: "sku", header: t("sku"), cell: (p) => <span className="text-muted-foreground">{p.sku ?? "—"}</span> },
    { id: "type", header: t("type"), cell: (p) => (p.type === "service" ? t("typeService") : t("typeProduct")) },
    {
      id: "price",
      header: t("price"),
      align: "right",
      phone: true,
      sortValue: (p) => Number(p.price ?? 0),
      cell: (p) => <span className="tabular-nums">{fmtPrice(p)}</span>,
    },
    {
      id: "status",
      header: t("status"),
      phone: true,
      cell: (p) => <Badge variant={p.active ? "success" : "secondary"}>{p.active ? t("active") : t("inactive")}</Badge>,
    },
    {
      id: "actions",
      header: tCommon("actions"),
      align: "right",
      cell: (p) => (
        <div className="flex items-center justify-end gap-1">
          <Button asChild variant="ghost" size="icon" aria-label={tCommon("edit")}>
            <Link href={`/${locale}/products/${p.id}/edit`}>
              <Pencil className="h-4 w-4" />
            </Link>
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label={tCommon("delete")}
            onClick={() => handleDelete(p)}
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
          <Link href={`/${locale}/products/new`}>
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

      {error && (
        <Notice>{error}</Notice>
      )}

      <Card className="overflow-hidden">
        <DataTable<Product>
          columns={columns}
          rows={items}
          getRowId={(p) => p.id}
          loading={loading}
          empty={
            <EmptyState
              icon={Package}
              title={t("empty")}
              actionLabel={t("new")}
              actionHref={`/${locale}/products/new`}
            />
          }
        />
      </Card>

      {productsQuery.hasNextPage && (
        <div className="flex justify-center">
          <Button
            type="button"
            variant="outline"
            onClick={() => productsQuery.fetchNextPage()}
            disabled={productsQuery.isFetchingNextPage}
          >
            {productsQuery.isFetchingNextPage ? tCommon("loading") : tCommon("loadMore")}
          </Button>
        </div>
      )}
    </div>
  );
}
