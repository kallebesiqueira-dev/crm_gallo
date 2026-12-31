"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import {
  DndContext,
  DragOverlay,
  MouseSensor,
  TouchSensor,
  closestCorners,
  useDroppable,
  useSensor,
  useSensors,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { useDraggable } from "@dnd-kit/core";
import { Plus, Trash2 } from "lucide-react";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useConfirm } from "@/components/confirm-dialog";
import { api, ApiError, type Deal, type DealStage } from "@/lib/api";
import { getToken } from "@/lib/auth";
import { EggShape } from "@/components/dashboard/egg";
import { cn, dayDate, money } from "@/lib/utils";
import { ActionIcon } from "@/lib/action-icons";

const STAGES: DealStage[] = [
  "new",
  "qualified",
  "proposal_sent",
  "negotiation",
  "won",
  "lost",
];

export default function PipelinePage() {
  const t = useTranslations("pipeline");
  const tStages = useTranslations("leads.stages");
  const tCommon = useTranslations("common");
  const locale = useLocale();
  const confirm = useConfirm();
  const [deals, setDeals] = useState<Deal[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleDelete(deal: Deal) {
    const ok = await confirm({
      title: tCommon("confirmTrash"),
      tone: "danger",
      confirmLabel: tCommon("delete"),
    });
    if (!ok) return;
    const token = getToken();
    if (!token) return;
    setError(null);
    try {
      await api.deleteDeal(token, deal.id);
      setDeals((prev) => prev.filter((d) => d.id !== deal.id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    }
  }

  // Mouse drags after 6px; touch drags after a 220ms long-press (so normal
  // page scroll still works on phones — a bare PointerSensor loses the
  // gesture to scrolling on iOS and the kanban can't be dragged at all).
  const sensors = useSensors(
    useSensor(MouseSensor, { activationConstraint: { distance: 6 } }),
    useSensor(TouchSensor, { activationConstraint: { delay: 220, tolerance: 8 } }),
  );

  useEffect(() => {
    const token = getToken();
    if (!token) return;
    api.listDeals(token).then(setDeals).catch(() => setDeals([]));
  }, []);

  const byStage = useMemo(() => {
    const groups: Record<DealStage, Deal[]> = {
      new: [],
      qualified: [],
      proposal_sent: [],
      negotiation: [],
      won: [],
      lost: [],
    };
    for (const d of deals) groups[d.stage].push(d);
    for (const stage of STAGES) {
      groups[stage].sort((a, b) => a.sort_index - b.sort_index);
    }
    return groups;
  }, [deals]);

  const activeDeal = deals.find((d) => d.id === activeId) ?? null;

  function onDragStart(e: DragStartEvent) {
    setActiveId(String(e.active.id));
  }

  async function onDragEnd(e: DragEndEvent) {
    setActiveId(null);
    const { active, over } = e;
    if (!over) return;
    const dealId = String(active.id);
    const overId = String(over.id);
    // over.id may be a stage (when dropped on column) or a deal id (when dropped on another card).
    let targetStage: DealStage;
    if ((STAGES as readonly string[]).includes(overId)) {
      targetStage = overId as DealStage;
    } else {
      const overDeal = deals.find((d) => d.id === overId);
      if (!overDeal) return;
      targetStage = overDeal.stage;
    }
    const moving = deals.find((d) => d.id === dealId);
    if (!moving || moving.stage === targetStage) return;

    // The card lands on top of its new column, where the person is looking.
    const newSortIndex = Math.min(1, ...byStage[targetStage].map((d) => d.sort_index)) - 1;

    setDeals((prev) =>
      prev.map((d) =>
        d.id === dealId ? { ...d, stage: targetStage, sort_index: newSortIndex } : d,
      ),
    );

    const token = getToken();
    if (!token) return;
    try {
      const updated = await api.moveDeal(token, dealId, targetStage, newSortIndex, moving.version);
      setDeals((prev) => prev.map((d) => (d.id === dealId ? updated : d)));
    } catch (e) {
      if (e instanceof ApiError && e.status === 412) {
        setError(tCommon("versionConflict"));
      }
      // revert (and resync version) on any failure
      const refreshed = await api.listDeals(token);
      setDeals(refreshed);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{t("title")}</h1>
        <Button asChild>
          <Link href={`/${locale}/pipeline/new`}>
            <Plus className="h-4 w-4" />
            {t("new")}
          </Link>
        </Button>
      </div>

      {error && (
        <Notice>{error}</Notice>
      )}

      <DndContext
        // Refocusing the card after a drop would scroll the page to it.
        accessibility={{ restoreFocus: false }}
        sensors={sensors}
        collisionDetection={closestCorners}
        onDragStart={onDragStart}
        onDragEnd={onDragEnd}
      >
        <div className="-mx-3 flex snap-x scroll-px-3 gap-3 overflow-x-auto px-3 pb-4 sm:-mx-6 sm:scroll-px-6 sm:px-6 xl:mx-0 xl:grid xl:grid-cols-6 xl:px-0">
          {STAGES.map((stage) => (
            <Column
              key={stage}
              stage={stage}
              label={tStages(stage)}
              deals={byStage[stage]}
              onDelete={handleDelete}
              deleteLabel={tCommon("delete")}
            />
          ))}
        </div>
        <DragOverlay>
          {activeDeal ? (
            <div className="rotate-1">
              <DealCard deal={activeDeal} dragging />
            </div>
          ) : null}
        </DragOverlay>
      </DndContext>
    </div>
  );
}

function Column({
  stage,
  label,
  deals,
  onDelete,
  deleteLabel,
}: {
  stage: DealStage;
  label: string;
  deals: Deal[];
  onDelete?: (deal: Deal) => void;
  deleteLabel?: string;
}) {
  const locale = useLocale();
  const t = useTranslations("pipeline");
  const { setNodeRef, isOver } = useDroppable({ id: stage });
  const total = deals.reduce((acc, d) => acc + d.value, 0);

  return (
    <div
      ref={setNodeRef}
      className={cn(
        "magic flex max-h-[calc(100dvh-10.5rem)] min-h-[60dvh] w-[17rem] shrink-0 snap-start flex-col rounded-[1.75rem] bg-card p-3 transition-shadow xl:w-auto",
        isOver && "ring-2 ring-primary",
      )}
    >
      <div className="mb-3 flex items-center gap-2.5">
        <EggShape stage={stage} className="h-10 w-8 shrink-0" />
        <div className="min-w-0">
          <div className="truncate font-display text-base font-semibold tracking-tight">
            {label}
          </div>
          <div className="text-xs text-muted-foreground">
            {deals.length} · {money(total, deals[0]?.currency ?? "EUR", locale, 0)}
          </div>
        </div>
      </div>
      <div className="-mx-1 min-h-0 flex-1 space-y-2 overflow-y-auto px-1 pb-1 [scrollbar-width:thin]">
        {deals.map((d) => (
          <DealCard key={d.id} deal={d} onDelete={onDelete} deleteLabel={deleteLabel} />
        ))}
        {deals.length === 0 && (
          <div className="rounded-2xl border-2 border-dashed px-3 py-10 text-center text-sm text-muted-foreground">
            {t("dropHere")}
          </div>
        )}
      </div>
    </div>
  );
}

function DealCard({
  deal,
  dragging,
  onDelete,
  deleteLabel,
}: {
  deal: Deal;
  dragging?: boolean;
  onDelete?: (deal: Deal) => void;
  deleteLabel?: string;
}) {
  const locale = useLocale();
  const t = useTranslations("pipeline");
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: deal.id,
  });
  return (
    <Card
      ref={setNodeRef}
      className={cn(
        "relative rounded-2xl border-0 bg-muted p-3.5 transition-colors hover:bg-accent",
        dragging && "shadow-2xl",
        isDragging && !dragging && "opacity-40",
      )}
    >
      {/* Drag handle covers the whole card except the delete button.
          touch-manipulation keeps taps/scroll responsive while letting the
          TouchSensor's long-press take over the gesture for dragging. */}
      <div
        {...listeners}
        {...attributes}
        className="cursor-grab touch-manipulation active:cursor-grabbing"
      >
        <div className="pr-8 text-base font-medium leading-snug">
          <a
            href={`/${locale}/pipeline/${deal.id}`}
            onPointerDown={(e) => e.stopPropagation()}
            onClick={(e) => e.stopPropagation()}
            className="hover:underline"
          >
            {deal.title}
          </a>
        </div>
        <div className="mt-1 flex items-center justify-between text-xs">
          <span className="text-sm font-semibold tabular-nums">
            {money(deal.value, deal.currency, locale, 0)}
          </span>
          <Badge variant="outline" className="bg-card">
            {deal.probability}%
          </Badge>
        </div>
        {deal.expected_close_date && (
          <div className="mt-1 text-xs text-muted-foreground">
            {dayDate(deal.expected_close_date).toLocaleDateString(locale)}
          </div>
        )}
        {deal.next_action_at ? (
          <div className={cn(
            "mt-1.5 inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs",
            new Date(deal.next_action_at) < new Date()
              ? "bg-coral text-ink"
              : new Date(deal.next_action_at).toDateString() === new Date().toDateString()
              ? "bg-sun text-ink"
              : "bg-card text-muted-foreground",
          )}>
            <ActionIcon type={deal.next_action_type} className="h-3 w-3" />
            <span>{new Date(deal.next_action_at).toLocaleDateString(locale)}</span>
          </div>
        ) : (
          <div className="mt-1.5 text-xs text-muted-foreground">
            {t("noFollowUp")}
          </div>
        )}
      </div>
      {onDelete && (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onDelete(deal);
          }}
          aria-label={deleteLabel ?? "delete"}
          className="absolute right-1 top-1 grid h-10 w-10 place-items-center rounded-full text-muted-foreground outline-none transition-colors hover:bg-card hover:text-destructive focus-visible:ring-2 focus-visible:ring-ring"
        >
          <Trash2 className="h-4 w-4" />
        </button>
      )}
    </Card>
  );
}
