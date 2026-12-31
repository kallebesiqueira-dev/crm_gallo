"use client";

import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useLocale, useTranslations } from "next-intl";
import { ArrowUp, X } from "lucide-react";
import { AiText, ThinkingEggs } from "@/components/ai-text";
import { Rooster } from "@/components/rooster/rooster";
import { cn } from "@/lib/utils";
import { authedFetch } from "@/lib/api";
import { useFocusTrap } from "@/lib/use-focus-trap";

interface Msg {
  role: "user" | "assistant";
  content: string;
}

// Quick-action chips shown in the empty state (label + the prompt each sends).
const CHIPS = [
  { id: "pipeline", labelKey: "chipPipeline", promptKey: "promptPipeline" },
  { id: "proposal", labelKey: "chipProposal", promptKey: "promptProposal" },
  { id: "report", labelKey: "chipReport", promptKey: "promptReport" },
  { id: "customers", labelKey: "chipCustomers", promptKey: "promptCustomers" },
  { id: "email", labelKey: "chipEmail", promptKey: "promptEmail" },
] as const;

/**
 * Global AI assistant (skills.md §3 priority A — "Gemini in Gmail" redesign).
 * A bottom-sheet on mobile (rounded top, drag handle, dashboard visible behind
 * a soft blur) and a floating panel anchored bottom-right on desktop — never a
 * full-screen page. The empty state leads with a brand-gradient greeting; once
 * a conversation starts the messages stream in (SSE, reused as-is). Enter sends,
 * Shift+Enter adds a newline. Portaled to <body> so the top bar's backdrop-blur
 * doesn't trap the fixed sheet; sized with dvh so the composer clears the iOS
 * toolbar. Colors follow the project tokens + the dashboard brand gradient.
 */
export function AssistantPanel({
  open,
  onClose,
  initialPrompt = "",
}: {
  open: boolean;
  onClose: () => void;
  initialPrompt?: string;
}) {
  const tNav = useTranslations("nav");
  const t = useTranslations("assistant");
  const tChat = useTranslations("chatbot");
  const locale = useLocale();
  const [mounted, setMounted] = useState(false);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const panelRef = useRef<HTMLElement>(null);

  useEffect(() => setMounted(true), []);

  // Esc closes + background scroll lock while open.
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [open, onClose]);

  useFocusTrap(panelRef, open && mounted, { initialFocus: inputRef });

  // Auto-grow the composer up to a few lines.
  useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 128)}px`;
  }, [input]);

  // Send a prompt the opener passed in (e.g. a dashboard quick-action chip),
  // once per open cycle.
  const autoSentRef = useRef(false);
  useEffect(() => {
    if (!open) {
      autoSentRef.current = false;
      return;
    }
    if (initialPrompt && !autoSentRef.current) {
      autoSentRef.current = true;
      void sendText(initialPrompt);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, initialPrompt]);

  // The last bubble becomes a sentence people can read, never a raw error.
  function fail() {
    setMessages((prev) => [...prev.slice(0, -1), { role: "assistant", content: tChat("error") }]);
  }

  async function sendText(text: string) {
    const content = text.trim();
    if (!content || busy) return;

    // The API reads the last turns only, and none of them longer than this.
    const history = messages
      .filter((m) => m.content.trim())
      .slice(-12)
      .map((m) => ({ role: m.role, content: m.content.slice(0, 4000) }));
    setMessages((prev) => [...prev, { role: "user", content }, { role: "assistant", content: "" }]);
    setInput("");
    setBusy(true);

    try {
      const res = await authedFetch("/api/assistant/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: content.slice(0, 4000), locale, history }),
      });

      if (!res.ok || !res.body) {
        fail();
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let answered = false;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const raw = line.slice(6);
          if (raw === "[DONE]") break;
          try {
            const parsed = JSON.parse(raw) as { token?: string; error?: string };
            if (parsed.token) {
              answered = true;
              setMessages((prev) => {
                const updated = [...prev];
                updated[updated.length - 1] = {
                  role: "assistant",
                  content: updated[updated.length - 1].content + parsed.token,
                };
                return updated;
              });
              bottomRef.current?.scrollIntoView({ behavior: "smooth" });
            }
            if (parsed.error) {
              answered = true;
              fail();
            }
          } catch {
            // ignore malformed SSE line
          }
        }
      }
      if (!answered) fail();
    } catch {
      fail();
    } finally {
      setBusy(false);
    }
  }

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    void sendText(input);
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void sendText(input);
    }
  }

  if (!mounted || !open) return null;

  const hasConvo = messages.length > 0;

  return createPortal(
    <>
      <div
        className="fixed inset-0 z-[94] bg-foreground/40 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden="true"
      />
      <aside
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-label={tNav("assistant")}
        className={cn(
          "fixed z-[95] flex flex-col border bg-card text-card-foreground shadow-2xl",
          "animate-in slide-in-from-bottom duration-200",
          // mobile: bottom-sheet
          "inset-x-0 bottom-0 max-h-[88dvh] rounded-t-[2rem]",
          // desktop: floating panel anchored bottom-right
          "sm:inset-x-auto sm:bottom-6 sm:right-6 sm:left-auto sm:w-[26rem] sm:max-h-[calc(100dvh_-_3rem)] sm:rounded-[2rem]",
        )}
      >
        <header className="relative shrink-0 rounded-t-[1.9rem] bg-[radial-gradient(85%_170%_at_82%_115%,#ffcc6b_0%,#ff993d_24%,#ff5b3a_46%,#6a3df0_82%)] py-5 pl-5 pr-40 text-cream sm:rounded-t-[1.9rem]">
          <button
            type="button"
            onClick={onClose}
            aria-label={t("close")}
            className="mb-2 grid h-10 w-10 place-items-center rounded-full bg-ink/25 outline-none transition-colors hover:bg-ink/45 focus-visible:ring-2 focus-visible:ring-cream"
          >
            <X className="h-5 w-5" aria-hidden />
          </button>
          <p className="font-display text-xl font-bold leading-tight tracking-tight">{t("hero")}</p>
          <span className="absolute bottom-0 right-1 h-40 w-40 overflow-hidden">
            <Rooster
              mood={busy ? (messages.at(-1)?.content ? "talk" : "think") : "idle"}
              className="absolute bottom-0 left-1/2 w-[10.7rem] -translate-x-1/2"
            />
          </span>
        </header>

        <div className="flex-1 overflow-y-auto px-4">
          {!hasConvo ? (
            <div className="flex flex-col gap-2 py-6">
              <p className="leading-relaxed text-muted-foreground">{t("empty")}</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {CHIPS.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => void sendText(t(c.promptKey))}
                    disabled={busy}
                    className="min-h-10 rounded-full bg-muted px-4 text-sm font-medium outline-none transition-colors hover:bg-sun hover:text-ink focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
                  >
                    {t(c.labelKey)}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div role="log" aria-live="polite" aria-busy={busy} className="space-y-3 py-3">
              {messages.map((m, i) => (
                <div
                  key={i}
                  className={cn(
                    "gallo-pop w-fit max-w-[88%] px-4 py-3 text-base leading-snug [overflow-wrap:anywhere]",
                    m.role === "user"
                      ? "ml-auto whitespace-pre-wrap rounded-[1.25rem_1.25rem_0.4rem_1.25rem] bg-ink text-cream dark:bg-cream dark:text-ink"
                      : "rounded-[0.4rem_1.25rem_1.25rem_1.25rem] bg-muted",
                  )}
                >
                  {m.role === "assistant" ? <AiText>{m.content}</AiText> : m.content}
                  {busy && i === messages.length - 1 && m.role === "assistant" && !m.content && (
                    <ThinkingEggs label={tChat("sending")} />
                  )}
                </div>
              ))}
              <div ref={bottomRef} />
            </div>
          )}
        </div>

        <form
          onSubmit={onSubmit}
          className="px-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3"
        >
          <div className="flex items-end gap-2 rounded-[1.75rem] bg-muted p-1.5 pl-5 focus-within:ring-2 focus-within:ring-ring">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={onKeyDown}
              rows={1}
              placeholder={t("placeholder")}
              disabled={busy}
              className="max-h-32 flex-1 resize-none bg-transparent py-2.5 text-base outline-none placeholder:text-muted-foreground disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={busy || !input.trim()}
              aria-label={t("placeholder")}
              className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-coral text-ink outline-none transition-transform hover:scale-105 focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
            >
              <ArrowUp className="h-5 w-5" aria-hidden />
            </button>
          </div>
          <p className="mt-2 text-center text-xs text-muted-foreground">{t("disclaimer")}</p>
        </form>
      </aside>
    </>,
    document.body,
  );
}
