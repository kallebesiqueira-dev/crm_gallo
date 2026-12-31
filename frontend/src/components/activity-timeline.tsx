"use client";

import { useEffect, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  Activity as ActivityIcon,
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  FileEdit,
  Mail,
  MessageSquare,
  Paperclip,
  Phone,
  PlusCircle,
  Sparkles,
  Trash2,
  Users,
} from "lucide-react";
import { Notice } from "@/components/notice";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, type ActivityEntry } from "@/lib/api";
import { dateTime } from "@/lib/utils";

/**
 * User-facing timeline rendered on lead / customer / deal detail
 * pages. Reads `GET /api/activities?entity_type=&entity_id=`.
 *
 * Renders each row with:
 *   - icon mapped from the activity `type` slug
 *   - localised primary line (built from `type` + `metadata_json`
 *     for structured types like stage_change, or `content` for free-
 *     form types like note_added)
 *   - actor name + relative timestamp
 *
 * Unknown types degrade to a generic "activity" label + icon. New
 * types in the backend `ActivityType` enum land here without code
 * changes; only adding a translation + icon is needed for the
 * polished look.
 */

interface Props {
  entityType: "lead" | "customer" | "deal" | "company";
  entityId: string;
}

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  created: PlusCircle,
  updated: FileEdit,
  deleted: Trash2,
  restored: Sparkles,
  stage_change: ArrowRight,
  ai_scored: Sparkles,
  next_action_set: CalendarClock,
  note_added: MessageSquare,
  file_attached: Paperclip,
  file_removed: Paperclip,
  call: Phone,
  meeting: Users,
  email_sent: Mail,
  email_received: Mail,
  task_completed: CheckCircle2,
  imported: PlusCircle,
  system: ActivityIcon,
};

export function ActivityTimeline({ entityType, entityId }: Props) {
  const t = useTranslations("activity");
  const [items, setItems] = useState<ActivityEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .listActivities(entityType, entityId, { limit: 50 })
      .then((data) => {
        if (!cancelled) setItems(data);
      })
      .catch((e) => {
        if (!cancelled) setError(e instanceof Error ? e.message : "Load failed");
      });
    return () => {
      cancelled = true;
    };
  }, [entityType, entityId]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <ActivityIcon className="h-4 w-4" />
          {t("title")}
        </CardTitle>
      </CardHeader>
      <CardContent>
        {error && <Notice>{error}</Notice>}
        {error ? null : items === null ? (
          <p className="text-sm text-muted-foreground">{t("loading")}</p>
        ) : items.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("empty")}</p>
        ) : (
          <ol className="space-y-3">
            {items.map((it) => (
              <TimelineRow key={it.id} entry={it} t={t} />
            ))}
          </ol>
        )}
      </CardContent>
    </Card>
  );
}

function TimelineRow({
  entry,
  t,
}: {
  entry: ActivityEntry;
  t: ReturnType<typeof useTranslations>;
}) {
  const Icon = ICONS[entry.type] ?? ActivityIcon;
  const locale = useLocale();
  const tAll = useTranslations();
  const label = labelFor(entry, t, tAll, locale);
  const actor = entry.actor_name || entry.actor_email || t("systemActor");
  return (
    <li className="flex gap-3">
      <div className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-muted">
        <Icon className="h-4 w-4 text-primary" />
      </div>
      <div className="min-w-0 flex-1">
        <div className="text-sm">{label}</div>
        <div className="text-xs text-muted-foreground">
          {actor} · {dateTime(entry.created_at, locale)}
        </div>
      </div>
    </li>
  );
}

/**
 * Build the human label for one row. Structured types
 * (stage_change, ai_scored) parse `metadata_json` so the line reads
 * "Stage: new → qualified" rather than a generic "updated". For
 * unknown types fall back to the type slug verbatim (signals "we
 * should add a translation" without breaking the page).
 */
function labelFor(
  entry: ActivityEntry,
  t: ReturnType<typeof useTranslations>,
  tAll: ReturnType<typeof useTranslations>,
  locale: string,
): string {
  // Slugs from the server, in words. One nobody translated stays as it is.
  const word = (group: string, slug: unknown) =>
    tAll.has(`${group}.${slug}`) ? tAll(`${group}.${slug}`) : String(slug ?? "?");
  const meta = parseMeta(entry.metadata_json);
  switch (entry.type) {
    case "created":
      return t("typeCreated");
    case "updated":
      return t("typeUpdated");
    case "deleted":
      return t("typeDeleted");
    case "restored":
      return t("typeRestored");
    case "stage_change":
      return t("typeStageChange", {
        from: word("leads.stages", meta?.from),
        to: word("leads.stages", meta?.to),
      });
    case "ai_scored":
      return t("typeAiScored", {
        score: String(meta?.score ?? "?"),
        priority: word("tasks.priorities", meta?.priority),
      });
    case "next_action_set": {
      const type = word("pipeline.actions", meta?.next_action_type);
      const at = meta?.next_action_at
        ? dateTime(String(meta.next_action_at), locale)
        : null;
      return at ? t("typeNextActionSet", { type, at }) : t("typeNextActionCleared");
    }
    case "note_added":
      return entry.content || t("typeNoteAdded");
    case "file_attached":
      return t("typeFileAttached", { name: entry.content || "file" });
    case "file_removed":
      return t("typeFileRemoved", { name: entry.content || "file" });
    case "call":
      return entry.content || t("typeCall");
    case "meeting":
      return entry.content || t("typeMeeting");
    case "email_sent":
      return entry.content || t("typeEmailSent");
    case "email_received":
      return entry.content || t("typeEmailReceived");
    case "task_completed":
      return entry.content || t("typeTaskCompleted");
    case "imported":
      return t("typeImported");
    case "system":
      return entry.content || t("typeSystem");
    default:
      return entry.content || entry.type;
  }
}

function parseMeta(raw: string | null): Record<string, unknown> | null {
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}
