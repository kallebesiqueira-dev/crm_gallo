"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { Loader2, Plus, ShieldAlert, Trash2, Users, X } from "lucide-react";
import { useConfirm } from "@/components/confirm-dialog";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError, type Team } from "@/lib/api";
import { cn } from "@/lib/utils";

/**
 * Admin/manager-only team management card on /settings.
 *
 * Capabilities (v1):
 *   - List teams in the current org + their members
 *   - Create a new team (auto-slug from name)
 *   - Soft-delete a team (members unassigned, leads/deals keep their
 *     data, just with team_id cleared)
 *   - Remove a member from a team
 *
 * Out of scope here (follow-ups): inline rename, slug-edit form,
 * adding members (requires a user-picker — defer until we have a
 * proper /users listing endpoint), reassigning users between teams.
 *
 * The backend enforces the role check; this component just shows
 * a friendly "admin/manager only" notice when the API 403s.
 */
interface Props {
  canManage: boolean;
}

export function TeamsCard({ canManage }: Props) {
  const t = useTranslations("teams");
  const confirm = useConfirm();
  const [teams, setTeams] = useState<Team[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);
  const [pendingDelete, setPendingDelete] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      setTeams(await api.listTeams());
      setError(null);
    } catch (e) {
      // 403 → non-privileged user landed here; show friendly notice.
      if (e instanceof ApiError && e.detail === "Insufficient role") {
        setTeams([]);
      } else {
        setError(e instanceof Error ? e.message : "Load failed");
      }
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    const name = newName.trim();
    if (!name) return;
    setCreating(true);
    setError(null);
    try {
      await api.createTeam(name);
      setNewName("");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    } finally {
      setCreating(false);
    }
  }

  async function remove(team: Team) {
    if (!(await confirm({ title: t("confirmDelete", { name: team.name }), tone: "danger" }))) return;
    setPendingDelete(team.id);
    setError(null);
    try {
      await api.deleteTeam(team.id);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed");
    } finally {
      setPendingDelete(null);
    }
  }

  async function unassign(team: Team, userId: string) {
    if (!(await confirm({ title: t("confirmUnassign"), tone: "danger" }))) return;
    setError(null);
    try {
      await api.removeTeamMember(team.id, userId);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Remove failed");
    }
  }

  return (
    <Card className="lg:col-span-2">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Users className="h-4 w-4" />
          {t("title")}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-5">
        {!canManage && (
          <div className="flex items-center gap-2 rounded-2xl border border-transparent bg-sun/20 p-3 text-sm text-amber-900 dark:text-amber-200">
            <ShieldAlert className="h-4 w-4" />
            {t("adminOnly")}
          </div>
        )}

        {error && <Notice>{error}</Notice>}

        {canManage && (
          <form onSubmit={create} className="flex items-end gap-2">
            <div className="flex-1 space-y-1.5">
              <Label htmlFor="new_team_name">{t("nameLabel")}</Label>
              <Input
                id="new_team_name"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder={t("namePlaceholder")}
                required
              />
            </div>
            <Button type="submit" disabled={creating || !newName.trim()}>
              {creating ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Plus className="h-4 w-4" />
              )}
              {t("create")}
            </Button>
          </form>
        )}

        {teams === null ? (
          <div className="grid place-items-center py-6">
            <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
          </div>
        ) : teams.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("empty")}</p>
        ) : (
          <ul className="space-y-3">
            {teams.map((team) => (
              <li key={team.id} className="rounded-3xl bg-muted/60 p-4">
                <div className="mb-2 flex items-center justify-between gap-3">
                  <div>
                    <div className="font-medium">{team.name}</div>
                    <div className="text-xs text-muted-foreground">
                      {t("memberCount", { count: team.member_count })}
                    </div>
                  </div>
                  {canManage && (
                    <button
                      type="button"
                      onClick={() => remove(team)}
                      disabled={pendingDelete === team.id}
                      aria-label={t("delete")}
                      className={cn(
                        "inline-grid h-10 w-10 shrink-0 place-items-center rounded-full text-muted-foreground transition-colors",
                        "hover:bg-destructive/10 hover:text-destructive",
                      )}
                    >
                      {pendingDelete === team.id ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Trash2 className="h-4 w-4" />
                      )}
                    </button>
                  )}
                </div>
                {team.members.length > 0 ? (
                  <ul className="flex flex-wrap gap-1.5">
                    {team.members.map((m) => (
                      <li
                        key={m.user_id}
                        className="flex items-center gap-1 rounded-full bg-card py-0.5 pl-3 pr-1 text-sm"
                      >
                        <span>{m.full_name}</span>
                        {canManage && (
                          <button
                            type="button"
                            onClick={() => unassign(team, m.user_id)}
                            aria-label={t("removeMember")}
                            className="grid h-8 w-8 place-items-center rounded-full text-muted-foreground hover:text-destructive"
                          >
                            <X className="h-4 w-4" />
                          </button>
                        )}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-muted-foreground">{t("noMembers")}</p>
                )}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
