"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { Bookmark, BookmarkPlus, X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { useConfirm } from "@/components/confirm-dialog";
import { Button } from "@/components/ui/button";
import { api, type SavedSegment, type TaggableEntity } from "@/lib/api";
import { getToken } from "@/lib/auth";

/**
 * Saved-segment (stored list filter) bar for a list page.
 *
 * Lists the org's saved segments for this entity type as one-click chips that
 * push their stored filter blob back to the parent. "Save current" snapshots
 * the page's live filters under a name. Filters are opaque JSON — the parent
 * owns both producing `currentFilters` and interpreting them on apply.
 */
interface Props {
  entityType: TaggableEntity;
  currentFilters: Record<string, unknown>;
  onApply: (filters: Record<string, unknown>) => void;
}

export function SegmentBar({ entityType, currentFilters, onApply }: Props) {
  const t = useTranslations("segments");
  const confirm = useConfirm();
  // null: closed. A string: the name being typed.
  const [name, setName] = useState<string | null>(null);
  const [segments, setSegments] = useState<SavedSegment[]>([]);

  async function refresh() {
    const token = getToken();
    if (!token) return;
    try {
      setSegments(await api.listSegments(token, entityType));
    } catch {
      setSegments([]);
    }
  }

  useEffect(() => {
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [entityType]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    const token = getToken();
    if (!token) return;
    if (!name?.trim()) return;
    try {
      await api.createSegment(token, {
        entity_type: entityType,
        name: name.trim(),
        filters: currentFilters,
      });
      setName(null);
      await refresh();
    } catch {
      /* ignore — non-critical */
    }
  }

  async function remove(seg: SavedSegment) {
    const token = getToken();
    if (!token) return;
    if (!(await confirm({ title: t("confirmDelete", { name: seg.name }), tone: "danger" }))) return;
    try {
      await api.deleteSegment(token, seg.id);
      await refresh();
    } catch {
      /* ignore */
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-1.5">
      <span className="flex items-center gap-1.5 text-sm text-muted-foreground">
        <Bookmark className="h-4 w-4" />
        {t("title")}
      </span>
      {segments.length === 0 ? (
        null
      ) : (
        segments.map((seg) => (
          <span
            key={seg.id}
            className="inline-flex h-10 items-center rounded-full bg-card pl-4 pr-1 text-sm sm:h-9"
          >
            <button
              type="button"
              onClick={() => onApply(seg.filters)}
              className="font-medium hover:underline"
            >
              {seg.name}
            </button>
            <button
              type="button"
              onClick={() => remove(seg)}
              aria-label={t("delete")}
              className="grid h-8 w-8 place-items-center rounded-full text-muted-foreground hover:text-destructive"
            >
              <X className="h-3 w-3" />
            </button>
          </span>
        ))
      )}
      {name === null ? (
        <Button type="button" size="sm" variant="ghost" onClick={() => setName("")}>
          <BookmarkPlus className="h-4 w-4" />
          {t("save")}
        </Button>
      ) : (
        <form onSubmit={save} className="flex items-center gap-1.5">
          <Input
            autoFocus
            value={name}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => e.key === "Escape" && setName(null)}
            placeholder={t("savePrompt")}
            aria-label={t("savePrompt")}
            className="h-10 w-56 rounded-full"
          />
          <Button type="submit" size="sm" disabled={!name.trim()}>
            {t("save")}
          </Button>
        </form>
      )}
    </div>
  );
}
