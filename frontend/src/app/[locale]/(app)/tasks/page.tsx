"use client";

import { useEffect, useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { useQueryClient } from "@tanstack/react-query";
import {
  CalendarDays,
  CheckCircle2,
  Circle,
  ClipboardList,
  List,
  Loader2,
  Plus,
  Trash2,
} from "lucide-react";
import { Segmented } from "@/components/ui/segmented";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/empty-state";
import { TasksMonthView } from "@/components/tasks-month-view";
import { ApiError, type Task, type TaskPriority, type TaskStatus } from "@/lib/api";
import {
  tasksKeys,
  useCreateTask,
  useDeleteTask,
  useTasksInfinite,
  useUpdateTask,
} from "@/lib/use-tasks";
import { cn, dayDate, isPastDay } from "@/lib/utils";

type TasksView = "list" | "month";

const STATUSES: TaskStatus[] = ["todo", "in_progress", "done"];
const PRIORITIES: TaskPriority[] = ["low", "medium", "high"];

const STATUS_ICON: Record<TaskStatus, React.ReactNode> = {
  todo: <Circle className="h-4 w-4 text-muted-foreground" />,
  in_progress: <Loader2 className="h-4 w-4 text-primary" />,
  done: <CheckCircle2 className="h-4 w-4 text-emerald-500" />,
};

const PRIORITY_VARIANT: Record<TaskPriority, "secondary" | "warning" | "danger"> = {
  low: "secondary",
  medium: "warning",
  high: "danger",
};

export default function TasksPage() {
  const locale = useLocale();
  const t = useTranslations("tasks");
  const tCommon = useTranslations("common");
  const qc = useQueryClient();

  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState<TaskPriority>("medium");
  const [dueDate, setDueDate] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<TasksView>("list");

  const tasksQuery = useTasksInfinite();
  const tasks = useMemo(() => tasksQuery.data?.pages.flat() ?? [], [tasksQuery.data]);
  const createTask = useCreateTask();
  const updateTask = useUpdateTask();
  const deleteTask = useDeleteTask();

  // View mode: `?view=month` (the old /calendar deep link) wins, then the
  // last choice from localStorage. Read in an effect — no useSearchParams,
  // so the page needs no Suspense boundary.
  useEffect(() => {
    try {
      const fromUrl = new URLSearchParams(window.location.search).get("view");
      const stored = localStorage.getItem("tasks-view");
      const wanted = fromUrl ?? stored;
      if (wanted === "month" || wanted === "list") setView(wanted);
    } catch {
      /* stay on list */
    }
  }, []);

  function switchView(next: TasksView) {
    setView(next);
    try {
      localStorage.setItem("tasks-view", next);
      const url = new URL(window.location.href);
      url.searchParams.set("view", next);
      window.history.replaceState(null, "", url.toString());
    } catch {
      /* non-fatal: view still switches in-memory */
    }
  }

  async function create(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    await createTask.mutateAsync({ title: title.trim(), priority, due_date: dueDate || null });
    setTitle("");
    setPriority("medium");
    setDueDate("");
  }

  async function cycleStatus(task: Task) {
    const next = STATUSES[(STATUSES.indexOf(task.status) + 1) % STATUSES.length];
    setError(null);
    try {
      await updateTask.mutateAsync({ id: task.id, payload: { status: next }, version: task.version });
    } catch (e) {
      if (e instanceof ApiError && e.status === 412) {
        // The task changed under us — surface a conflict and refetch so the
        // row carries the fresh version for the next attempt.
        setError(tCommon("versionConflict"));
        qc.invalidateQueries({ queryKey: tasksKeys.list });
      } else {
        throw e;
      }
    }
  }

  function remove(task: Task) {
    deleteTask.mutate(task.id);
  }

  const loading = tasksQuery.isLoading;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{t("title")}</h1>
        <Segmented
          label={t("title")}
          value={view}
          onChange={switchView}
          options={[
            { value: "list", label: t("viewList"), icon: List },
            { value: "month", label: t("viewMonth"), icon: CalendarDays },
          ]}
        />
      </div>

      {error && <Notice>{error}</Notice>}

      <Card>
        <CardHeader>
          <CardTitle>{t("new")}</CardTitle>
        </CardHeader>
        <CardContent>
          {/* Mobile: stacked. Tablet: title on its own row, controls share one.
              Desktop: everything inline. */}
          <form onSubmit={create} className="grid grid-cols-1 gap-3 sm:grid-cols-3 lg:grid-cols-[1fr_auto_auto_auto]">
            <Input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder={t("placeholder")}
              required
              className="sm:col-span-3 lg:col-span-1"
            />
            <Select
              aria-label={t("priority")}
              value={priority}
              onChange={(e) => setPriority(e.target.value as TaskPriority)}
            >
              {PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {t(`priorities.${p}`)}
                </option>
              ))}
            </Select>
            <Input
              type="date"
              value={dueDate}
              onChange={(e) => setDueDate(e.target.value)}
              className="lg:w-44"
            />
            <Button type="submit" disabled={createTask.isPending}>
              <Plus className="h-4 w-4" />
              {t("add")}
            </Button>
          </form>
        </CardContent>
      </Card>

      {view === "month" ? (
        <TasksMonthView />
      ) : (
        <>
      <Card>
        <CardContent className="p-0">
          {loading ? (
            <ul className="divide-y">
              {Array.from({ length: 5 }).map((_, i) => (
                <li key={i} className="flex items-center gap-3 px-4 py-3">
                  <Skeleton className="h-4 w-4 shrink-0 rounded-full" />
                  <Skeleton className="h-4 flex-1" />
                  <Skeleton className="h-5 w-16 rounded-full" />
                </li>
              ))}
            </ul>
          ) : tasks.length === 0 ? (
            <EmptyState
              icon={ClipboardList}
              title={t("empty")}
            />
          ) : (
            <ul className="divide-y">
              {tasks.map((task) => (
                <li
                  key={task.id}
                  className="flex items-center gap-3 px-4 py-3 sm:px-6"
                >
                  <button
                    type="button"
                    onClick={() => cycleStatus(task)}
                    className="-m-2 grid h-10 w-10 shrink-0 place-items-center rounded-full outline-none transition-colors hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring"
                    aria-label={`${t("changeStatus")}: ${t(`statuses.${task.status}`)}`}
                    title={t(`statuses.${task.status}`)}
                  >
                    {STATUS_ICON[task.status]}
                  </button>
                  <div className="min-w-0 flex-1">
                    <div
                      className={`truncate ${
                        task.status === "done" ? "text-muted-foreground line-through" : ""
                      }`}
                    >
                      {task.title}
                    </div>
                    {task.due_date && (
                      <div
                        className={
                          task.status !== "done" && isPastDay(task.due_date)
                            ? "text-xs font-medium text-red-600 dark:text-red-400"
                            : "text-xs text-muted-foreground"
                        }
                      >
                        {t("due")}: {dayDate(task.due_date).toLocaleDateString(locale)}
                      </div>
                    )}
                  </div>
                  <Badge variant={PRIORITY_VARIANT[task.priority]}>
                    {t(`priorities.${task.priority}`)}
                  </Badge>
                  <button
                    type="button"
                    onClick={() => remove(task)}
                    className="grid h-10 w-10 shrink-0 place-items-center rounded-full text-muted-foreground outline-none transition-colors hover:bg-destructive/10 hover:text-destructive focus-visible:ring-2 focus-visible:ring-ring"
                    aria-label={tCommon("delete")}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {tasksQuery.hasNextPage && (
        <div className="flex justify-center">
          <Button
            type="button"
            variant="outline"
            onClick={() => tasksQuery.fetchNextPage()}
            disabled={tasksQuery.isFetchingNextPage}
          >
            {tasksQuery.isFetchingNextPage ? <Loader2 className="h-4 w-4 animate-spin" /> : tCommon("loadMore")}
          </Button>
        </div>
      )}
        </>
      )}
    </div>
  );
}
