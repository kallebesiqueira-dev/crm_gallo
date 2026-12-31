"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ChevronLeft, Inbox, Link2, MessageCircle, Send, Target, Users } from "lucide-react";
import { EmptyState } from "@/components/empty-state";
import { Segmented } from "@/components/ui/segmented";
import { Notice } from "@/components/notice";
import { WhatsAppIcon } from "@/components/whatsapp-icon";
import { FormsQueue } from "@/components/forms-queue";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import {
  api,
  type Conversation,
  type ConversationMessage,
  type Customer,
  type Lead,
  type MessageStatus,
  type User,
  type WhatsAppAccount,
} from "@/lib/api";
import { getToken } from "@/lib/auth";

const CONVERSATIONS_POLL_MS = 15000;
const MESSAGES_POLL_MS = 6000;

type InboxChannel = "whatsapp" | "forms";

/**
 * Inbox = the communication hub. Channel pills switch between the WhatsApp
 * threads and the web-form lead queue (skills.md §4 rework: Forms → Inbox).
 * Deep-linkable via ?tab=forms; the choice persists in localStorage.
 */
export default function InboxPage() {
  const t = useTranslations("inbox");
  const [channel, setChannel] = useState<InboxChannel>("whatsapp");

  useEffect(() => {
    try {
      const fromUrl = new URLSearchParams(window.location.search).get("tab");
      const stored = localStorage.getItem("inbox-channel");
      const wanted = fromUrl ?? stored;
      if (wanted === "forms" || wanted === "whatsapp") setChannel(wanted);
    } catch {
      /* stay on whatsapp */
    }
  }, []);

  function switchChannel(next: InboxChannel) {
    setChannel(next);
    try {
      localStorage.setItem("inbox-channel", next);
      const url = new URL(window.location.href);
      url.searchParams.set("tab", next);
      window.history.replaceState(null, "", url.toString());
    } catch {
      /* non-fatal */
    }
  }

  return (
    <div className="space-y-4">
      <Segmented
        label={t("title")}
        value={channel}
        onChange={switchChannel}
        options={[
          { value: "whatsapp", label: "WhatsApp", icon: WhatsAppIcon },
          { value: "forms", label: t("channelForms"), icon: Inbox },
        ]}
      />
      {channel === "forms" ? <FormsQueue /> : <WhatsAppInbox />}
    </div>
  );
}

function WhatsAppInbox() {
  const t = useTranslations("inbox");
  const tCommon = useTranslations("common");
  const locale = useLocale();

  const [user, setUser] = useState<User | null>(null);
  const [accounts, setAccounts] = useState<WhatsAppAccount[] | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const timeFmt = useMemo(
    () => new Intl.DateTimeFormat(locale, { hour: "2-digit", minute: "2-digit" }),
    [locale],
  );
  const dayFmt = useMemo(
    () => new Intl.DateTimeFormat(locale, { day: "2-digit", month: "short" }),
    [locale],
  );

  const scrollRef = useRef<HTMLDivElement>(null);

  const loadAccounts = useCallback(async () => {
    const token = getToken();
    if (!token) return;
    try {
      setAccounts(await api.listWhatsAppAccounts(token));
    } catch {
      setAccounts([]);
    }
  }, []);

  const loadConversations = useCallback(async () => {
    const token = getToken();
    if (!token) return;
    try {
      setConversations(await api.listConversations(token));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    }
  }, []);

  const loadMessages = useCallback(async (conversationId: string) => {
    const token = getToken();
    if (!token) return;
    try {
      setMessages(await api.listMessages(token, conversationId));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    }
  }, []);

  // Initial load: who am I (for admin-gating connect) + accounts + threads.
  useEffect(() => {
    const token = getToken();
    if (!token) return;
    Promise.all([
      api.me(token).then(setUser).catch(() => {}),
      loadAccounts(),
      loadConversations(),
    ]).finally(() => setLoading(false));
  }, [loadAccounts, loadConversations]);

  // Poll the conversation list so new inbound threads / unread bumps appear.
  useEffect(() => {
    const id = setInterval(loadConversations, CONVERSATIONS_POLL_MS);
    return () => clearInterval(id);
  }, [loadConversations]);

  // When a thread is selected: load its messages, clear its unread badge,
  // and poll for new ones while it's open.
  useEffect(() => {
    if (!activeId) return;
    loadMessages(activeId);
    const token = getToken();
    if (token) {
      api.markConversationRead(token, activeId).then((conv) => {
        setConversations((prev) => prev.map((c) => (c.id === conv.id ? conv : c)));
      }).catch(() => {});
    }
    const id = setInterval(() => loadMessages(activeId), MESSAGES_POLL_MS);
    return () => clearInterval(id);
  }, [activeId, loadMessages]);

  // Keep the thread pinned to the newest message.
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages]);

  // With room for both columns, the newest conversation is already open.
  const newest = conversations[0]?.id;
  useEffect(() => {
    if (newest && window.matchMedia("(min-width: 768px)").matches) setActiveId((id) => id ?? newest);
  }, [newest]);

  const activeConv = conversations.find((c) => c.id === activeId) ?? null;

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    const token = getToken();
    const text = draft.trim();
    if (!token || !activeId || !text) return;
    setSending(true);
    setError(null);
    try {
      const msg = await api.sendMessage(token, activeId, text);
      setMessages((prev) => [...prev, msg]);
      setDraft("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setSending(false);
    }
  }

  function previewFor(c: Conversation): string {
    return c.last_message_preview ?? t("noMessagesYet");
  }

  function bodyFor(m: ConversationMessage): string {
    if (m.body) return m.body;
    if (m.type === "text") return "";
    return t("mediaPlaceholder", { type: t(`type.${m.type}`) });
  }

  function statusLabel(s: MessageStatus): string {
    return t(`status.${s}`);
  }

  const isAdmin = user?.role === "admin";

  if (loading) {
    return (
      <div className="grid h-[calc(100dvh-8rem)] place-items-center text-sm text-muted-foreground">
        {t("loading")}
      </div>
    );
  }

  // Empty state: no WhatsApp number connected yet.
  if (accounts && accounts.length === 0) {
    return <ConnectEmptyState isAdmin={isAdmin} onConnected={loadAccounts} />;
  }

  return (
    <div className="flex h-[calc(100dvh-9.75rem)] flex-col gap-4">
      <div>
        <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{t("title")}</h1>
        <p className="text-sm text-muted-foreground">{t("subtitle")}</p>
      </div>

      {error && (
        <Notice>{error}</Notice>
      )}

      <div className="grid min-h-0 flex-1 grid-cols-1 gap-4 md:grid-cols-[20rem_1fr]">
        {/* Conversation list */}
        <Card className={cn("flex min-h-0 flex-col overflow-hidden", activeConv && "max-md:hidden")}>
          <CardHeader className="border-b py-4">
            <CardTitle>
              {t("conversations")}
            </CardTitle>
          </CardHeader>
          <CardContent className="min-h-0 flex-1 overflow-y-auto p-0">
            {conversations.length === 0 ? (
              <p className="px-4 py-8 text-center text-xs text-muted-foreground">
                {t("noConversations")}
              </p>
            ) : (
              <ul className="divide-y">
                {conversations.map((c) => {
                  const active = c.id === activeId;
                  return (
                    <li key={c.id}>
                      <button
                        type="button"
                        onClick={() => setActiveId(c.id)}
                        className={cn(
                          "flex w-full items-start gap-3 px-5 py-4 text-left outline-none transition-colors focus-visible:bg-accent",
                          active ? "bg-accent" : "hover:bg-accent/50",
                        )}
                      >
                        <span className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-emerald-500/15 text-emerald-700 dark:text-emerald-300">
                          <MessageCircle className="h-4 w-4" />
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="flex items-center justify-between gap-2">
                            <span className="truncate font-medium">
                              {c.contact_name ?? c.contact_wa_id}
                            </span>
                            {c.last_message_at && (
                              <span className="shrink-0 text-xs text-muted-foreground">
                                {dayFmt.format(new Date(c.last_message_at))}
                              </span>
                            )}
                          </span>
                          <span className="mt-0.5 flex items-center justify-between gap-2">
                            <span className="truncate text-sm text-muted-foreground">
                              {previewFor(c)}
                            </span>
                            {c.unread_count > 0 && !active && (
                              <span className="grid h-6 min-w-6 shrink-0 place-items-center rounded-full bg-emerald-700 px-1 text-xs font-semibold text-white">
                                {c.unread_count}
                              </span>
                            )}
                          </span>
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </CardContent>
        </Card>

        {/* Thread */}
        <Card className={cn("flex min-h-0 flex-col overflow-hidden", !activeConv && "max-md:hidden")}>
          {!activeConv ? (
            <div className="grid flex-1 place-items-center p-8 text-center">
              <EmptyState icon={MessageCircle} title={t("selectConversation")} description={t("selectConversationBody")} />
            </div>
          ) : (
            <>
              <CardHeader className="flex-row items-center gap-1 space-y-0 border-b py-3">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className="-ml-3 md:hidden"
                  onClick={() => setActiveId(null)}
                  aria-label={tCommon("back")}
                >
                  <ChevronLeft className="h-5 w-5" />
                </Button>
                <CardTitle>
                  {activeConv.contact_name ?? activeConv.contact_wa_id}
                  <span className="ml-2 font-sans text-sm font-normal tracking-normal text-muted-foreground">
                    {activeConv.contact_wa_id}
                  </span>
                </CardTitle>
              </CardHeader>

              <ConversationLinkBar
                conversation={activeConv}
                onLinked={(updated) =>
                  setConversations((prev) =>
                    prev.map((c) => (c.id === updated.id ? updated : c)),
                  )
                }
              />

              <div ref={scrollRef} className="min-h-0 flex-1 space-y-2 overflow-y-auto bg-muted/30 p-4">
                {messages.length === 0 ? (
                  <p className="py-8 text-center text-xs text-muted-foreground">
                    {t("noMessagesYet")}
                  </p>
                ) : (
                  messages.map((m) => {
                    const out = m.direction === "outbound";
                    return (
                      <div
                        key={m.id}
                        className={cn("flex", out ? "justify-end" : "justify-start")}
                      >
                        <div
                          className={cn(
                            "max-w-[75%] rounded-3xl px-4 py-2.5 text-sm",
                            out
                              ? "rounded-br-md bg-emerald-700 text-white"
                              : "rounded-bl-md bg-card",
                          )}
                        >
                          <p className="whitespace-pre-wrap break-words">{bodyFor(m)}</p>
                          <p
                            className={cn(
                              "mt-1 flex items-center justify-end gap-1 text-xs",
                              out ? "text-white/85" : "text-muted-foreground",
                            )}
                          >
                            <span>{timeFmt.format(new Date(m.timestamp))}</span>
                            {out && (
                              <span className={cn(m.status === "failed" && "text-rose-200")}>
                                · {statusLabel(m.status)}
                              </span>
                            )}
                          </p>
                          {out && m.status === "failed" && m.error && (
                            <p className="mt-0.5 text-xs text-rose-100">{m.error}</p>
                          )}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>

              <form onSubmit={handleSend} className="flex items-center gap-2 border-t p-3">
                <Input
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  placeholder={t("messagePlaceholder")}
                  maxLength={4096}
                  aria-label={t("messagePlaceholder")}
                />
                <Button type="submit" disabled={sending || !draft.trim()} aria-label={t("send")}>
                  <Send className="h-4 w-4" />
                </Button>
              </form>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}

function ConnectEmptyState({
  isAdmin,
  onConnected,
}: {
  isAdmin: boolean;
  onConnected: () => void;
}) {
  const t = useTranslations("inbox");
  const [phoneNumberId, setPhoneNumberId] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [displayPhone, setDisplayPhone] = useState("");
  const [verifiedName, setVerifiedName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleConnect(e: React.FormEvent) {
    e.preventDefault();
    const token = getToken();
    if (!token || !phoneNumberId.trim() || !accessToken.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await api.connectWhatsAppAccount(token, {
        phone_number_id: phoneNumberId.trim(),
        access_token: accessToken.trim(),
        display_phone_number: displayPhone.trim() || null,
        verified_name: verifiedName.trim() || null,
      });
      onConnected();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{t("title")}</h1>
        <p className="text-sm text-muted-foreground">{t("subtitle")}</p>
      </div>

      <Card className="mx-auto max-w-xl">
        <CardHeader className="items-center text-center">
          <span className="mb-2 grid h-14 w-14 place-items-center text-emerald-600 dark:text-emerald-400">
            <WhatsAppIcon className="h-10 w-10" />
          </span>
          <CardTitle>{t("noAccounts")}</CardTitle>
          <p className="text-sm text-muted-foreground">{t("noAccountsBody")}</p>
        </CardHeader>
        <CardContent>
          {!isAdmin ? (
            <p className="rounded-2xl border bg-muted/40 px-3 py-2 text-center text-sm text-muted-foreground">
              {t("adminOnly")}
            </p>
          ) : (
            <form onSubmit={handleConnect} className="space-y-4">
              {error && (
                <Notice>{error}</Notice>
              )}
              <div className="space-y-1">
                <Label htmlFor="wa-pnid">{t("phoneNumberId")}</Label>
                <Input
                  id="wa-pnid"
                  value={phoneNumberId}
                  onChange={(e) => setPhoneNumberId(e.target.value)}
                  placeholder="123456789012345"
                  required
                />
              </div>
              <div className="space-y-1">
                <Label htmlFor="wa-token">{t("accessToken")}</Label>
                <Input
                  id="wa-token"
                  type="password"
                  value={accessToken}
                  onChange={(e) => setAccessToken(e.target.value)}
                  placeholder="EAAG…"
                  required
                />
                <p className="text-xs text-muted-foreground">{t("accessTokenHint")}</p>
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label htmlFor="wa-phone">{t("displayPhone")}</Label>
                  <Input
                    id="wa-phone"
                    value={displayPhone}
                    onChange={(e) => setDisplayPhone(e.target.value)}
                    placeholder="+55 11 98888-7777"
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="wa-name">{t("displayName")}</Label>
                  <Input
                    id="wa-name"
                    value={verifiedName}
                    onChange={(e) => setVerifiedName(e.target.value)}
                    placeholder={t("displayNamePlaceholder")}
                  />
                </div>
              </div>
              <Button type="submit" disabled={busy || !phoneNumberId.trim() || !accessToken.trim()}>
                {busy ? t("connecting") : t("connect")}
              </Button>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function recordName(r: Lead | Customer): string {
  const full = `${r.first_name} ${r.last_name}`.trim();
  return full || r.email || r.phone || "—";
}

// Bar under the thread header: shows which Lead/Customer the conversation is
// attached to and lets the user search-and-pick one. The backend /link route
// validates the target belongs to the org (RLS hides foreign rows → 404).
function ConversationLinkBar({
  conversation,
  onLinked,
}: {
  conversation: Conversation;
  onLinked: (updated: Conversation) => void;
}) {
  const t = useTranslations("inbox");
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState<"lead" | "customer">("lead");
  const [query, setQuery] = useState("");
  const [leads, setLeads] = useState<Lead[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [linkedLead, setLinkedLead] = useState<Lead | null>(null);
  const [linkedCustomer, setLinkedCustomer] = useState<Customer | null>(null);
  const [busy, setBusy] = useState(false);

  // Resolve the linked records' names for display (the Conversation only
  // carries their ids).
  useEffect(() => {
    const token = getToken();
    if (!token) return;
    if (conversation.lead_id) {
      api.getLead(token, conversation.lead_id).then(setLinkedLead).catch(() => setLinkedLead(null));
    } else {
      setLinkedLead(null);
    }
    if (conversation.customer_id) {
      api
        .getCustomer(token, conversation.customer_id)
        .then(setLinkedCustomer)
        .catch(() => setLinkedCustomer(null));
    } else {
      setLinkedCustomer(null);
    }
  }, [conversation.lead_id, conversation.customer_id]);

  // Debounced search while the picker is open.
  useEffect(() => {
    if (!open) return;
    const token = getToken();
    if (!token) return;
    const q = query.trim() || undefined;
    const handle = setTimeout(() => {
      if (tab === "lead") {
        api
          .listLeads(token, { q, limit: 8 })
          .then((p) => setLeads(p.items))
          .catch(() => setLeads([]));
      } else {
        api
          .listCustomers(token, { q, limit: 8 })
          .then((p) => setCustomers(p.items))
          .catch(() => setCustomers([]));
      }
    }, 250);
    return () => clearTimeout(handle);
  }, [open, tab, query]);

  async function pick(target: { lead_id?: string; customer_id?: string }) {
    const token = getToken();
    if (!token) return;
    setBusy(true);
    try {
      onLinked(await api.linkConversation(token, conversation.id, target));
      setOpen(false);
      setQuery("");
    } catch {
      /* leave the panel open so the user can retry */
    } finally {
      setBusy(false);
    }
  }

  const hasLink = linkedLead || linkedCustomer;
  const results = tab === "lead" ? leads : customers;

  return (
    <div className="border-b">
      <div className="flex flex-wrap items-center gap-2 px-4 py-2">
        <span className="text-xs text-muted-foreground">{t("linkedTo")}</span>
        {linkedLead && (
          <Badge variant="secondary" className="gap-1">
            <Target className="h-3 w-3" />
            {recordName(linkedLead)}
          </Badge>
        )}
        {linkedCustomer && (
          <Badge variant="secondary" className="gap-1">
            <Users className="h-3 w-3" />
            {recordName(linkedCustomer)}
          </Badge>
        )}
        {!hasLink && <span className="text-xs text-muted-foreground">{t("linkNotLinked")}</span>}
        <Button
          type="button"
          size="sm"
          variant="ghost"
          className="ml-auto h-7 gap-1 px-2 text-xs"
          onClick={() => setOpen((v) => !v)}
        >
          <Link2 className="h-3.5 w-3.5" />
          {hasLink ? t("linkChange") : t("link")}
        </Button>
      </div>

      {open && (
        <div className="space-y-2 bg-muted/30 px-4 pb-3 pt-1">
          <div className="flex gap-1">
            {(["lead", "customer"] as const).map((k) => (
              <button
                key={k}
                type="button"
                onClick={() => setTab(k)}
                className={cn(
                  "h-10 rounded-full px-4 text-sm font-medium transition-colors",
                  tab === k
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:bg-accent",
                )}
              >
                {k === "lead" ? t("tabLead") : t("tabCustomer")}
              </button>
            ))}
          </div>
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t("linkSearch")}
            
          />
          <ul className="max-h-48 divide-y overflow-y-auto rounded-2xl border bg-card">
            {results.length === 0 ? (
              <li className="px-3 py-4 text-center text-xs text-muted-foreground">
                {t("linkNoResults")}
              </li>
            ) : (
              results.map((r) => (
                <li key={r.id}>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      pick(tab === "lead" ? { lead_id: r.id } : { customer_id: r.id })
                    }
                    className="flex w-full flex-col items-start px-3 py-2 text-left transition-colors hover:bg-accent disabled:opacity-50"
                  >
                    <span className="text-sm font-medium">{recordName(r)}</span>
                    {(r.email || r.company) && (
                      <span className="text-xs text-muted-foreground">
                        {[r.company, r.email].filter(Boolean).join(" · ")}
                      </span>
                    )}
                  </button>
                </li>
              ))
            )}
          </ul>
        </div>
      )}
    </div>
  );
}
