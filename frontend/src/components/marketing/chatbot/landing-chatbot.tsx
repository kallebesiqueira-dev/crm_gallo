"use client";

// Floating pre-sales chatbot for the landing page. Self-contained + lazy-loaded
// (see the `dynamic(..., { ssr: false })` mount in the pricing/landing page),
// so it adds nothing to the first paint and never breaks the page if the
// backend/AI is offline — failures surface as an inline error + Retry, and the
// API itself falls back to a static professional answer (source: "fallback").
//
// Accessibility: launcher has aria-label/aria-expanded/aria-controls; the panel
// is a non-modal dialog; Esc closes and returns focus to the launcher; the
// input is labelled; Enter sends; the message log is an aria-live region.

import { useCallback, useEffect, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ArrowUp, ChevronDown, RefreshCw, X } from "lucide-react";
import { publicChatbot, type ChatTurn } from "@/lib/public-api";
import { cn } from "@/lib/utils";
import { AiText, ThinkingEggs } from "@/components/ai-text";
import { Rooster } from "@/components/rooster/rooster";

interface Msg {
  role: "user" | "assistant";
  content: string;
}

const MAX_INPUT = 2000;
const HISTORY_TURNS = 8;

export default function LandingChatbot() {
  const t = useTranslations("chatbot");
  const locale = useLocale();

  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  const [lastUserMsg, setLastUserMsg] = useState<string | null>(null);

  // Ready-made questions: open at first, folded once the talk begins.
  const [ready, setReady] = useState(true);
  const [crow, setCrow] = useState(0);
  // He talks for a moment after each answer arrives.
  const [talking, setTalking] = useState(false);

  const launcherRef = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Seed the greeting the first time the panel opens.
  useEffect(() => {
    if (open && messages.length === 0) {
      setMessages([{ role: "assistant", content: t("greeting") }]);
    }
  }, [open, messages.length, t]);

  const answers = messages.filter((m) => m.role === "assistant").length;
  useEffect(() => {
    if (!answers) return;
    setTalking(true);
    const id = setTimeout(() => setTalking(false), 2200);
    return () => clearTimeout(id);
  }, [answers]);

  // Focus the input when the panel opens.
  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  // Esc closes and returns focus to the launcher.
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        launcherRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  // Keep the latest message in view, a new answer from its first line.
  useEffect(() => {
    const log = scrollRef.current;
    if (!log) return;
    const last = log.children[messages.length - 1] as HTMLElement | undefined;
    const reading = !loading && !error && messages.at(-1)?.role === "assistant" && last;
    log.scrollTo({ top: reading ? last.offsetTop - 20 : log.scrollHeight, behavior: "smooth" });
  }, [messages, loading, error]);

  const send = useCallback(
    async (text: string) => {
      const clean = text.trim();
      if (!clean || loading) return;

      const history: ChatTurn[] = messages
        .filter((m) => m.content)
        .slice(-HISTORY_TURNS)
        .map((m) => ({ role: m.role, content: m.content }));

      setError(false);
      setLastUserMsg(clean);
      setInput("");
      setReady(false);
      setMessages((prev) => [...prev, { role: "user", content: clean }]);
      setLoading(true);
      try {
        const reply = await publicChatbot(clean, history, locale);
        setMessages((prev) => [...prev, { role: "assistant", content: reply.message }]);
      } catch {
        // Backend/network down — show retry. The page stays fully usable.
        setError(true);
      } finally {
        setLoading(false);
      }
    },
    [loading, messages, locale],
  );

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void send(input);
  };

  const suggestions = [t("suggest1"), t("suggest2"), t("suggest3")];

  return (
    <div
      className={cn(
        "fixed bottom-[max(1rem,env(safe-area-inset-bottom))] right-4 z-50 flex flex-col items-end gap-3 transition-[opacity,translate,visibility] duration-500 sm:bottom-6 sm:right-6",
        !open &&
          "[[data-cookie-notice]_&]:invisible [[data-cookie-notice]_&]:translate-y-8 [[data-cookie-notice]_&]:opacity-0 [[data-name-shown]_&]:invisible [[data-name-shown]_&]:translate-y-8 [[data-name-shown]_&]:opacity-0",
      )}
    >
      {open && (
        <div
          id="gallo-chatbot-panel"
          role="dialog"
          aria-modal="false"
          aria-label={t("title")}
          data-lenis-prevent
          className="gallo-open flex h-[min(38rem,calc(100dvh-9.5rem))] w-[min(25rem,calc(100vw-2rem))] flex-col rounded-[2rem] bg-cream text-ink shadow-[0_2.5rem_5rem_-1.5rem_rgba(23,13,31,0.55)]"
        >
          <header className="relative shrink-0 rounded-t-[2rem] bg-[radial-gradient(85%_170%_at_82%_115%,#ffcc6b_0%,#ff993d_24%,#ff5b3a_46%,#6a3df0_82%)] py-6 pl-6 pr-[11.5rem] text-cream">
            <p className="font-display text-2xl font-bold leading-none tracking-tight">{t("title")}</p>
            <p className="mt-2 text-sm font-medium leading-snug">{t("subtitle")}</p>
            {/* The comb goes over the top edge; the shirt ends with the header. */}
            <span className="absolute bottom-0 right-1 h-44 w-44 overflow-hidden rounded-br-none">
              <Rooster
                mood={loading ? "think" : talking ? "talk" : "idle"}
                crow={crow}
                className="absolute bottom-0 left-1/2 w-[11.8rem] -translate-x-1/2"
              />
            </span>
          </header>

          <div
            ref={scrollRef}
            className="relative flex min-h-0 flex-1 flex-col gap-2.5 overflow-y-auto overscroll-contain px-4 py-5"
            role="log"
            aria-live="polite"
            aria-atomic="false"
          >
            {messages.map((m, i) => (
              <div
                key={i}
                className={cn(
                  "gallo-pop max-w-[86%] px-4 py-3 text-base leading-snug [overflow-wrap:anywhere]",
                  m.role === "user"
                    ? "self-end whitespace-pre-wrap rounded-[1.25rem_1.25rem_0.4rem_1.25rem] bg-ink text-cream"
                    : "self-start rounded-[0.4rem_1.25rem_1.25rem_1.25rem] bg-white",
                )}
              >
                {m.role === "assistant" ? <AiText>{m.content}</AiText> : m.content}
              </div>
            ))}

            {loading && (
              <div className="gallo-pop w-fit rounded-[0.4rem_1.25rem_1.25rem_1.25rem] bg-white px-4 py-4">
                <ThinkingEggs label={t("sending")} />
              </div>
            )}

            {error && (
              <div role="alert" className="flex flex-col items-start gap-2 rounded-3xl bg-white px-4 py-3">
                <span>{t("error")}</span>
                <button
                  type="button"
                  onClick={() => lastUserMsg && void send(lastUserMsg)}
                  className="inline-flex min-h-10 items-center gap-2 rounded-full bg-coral px-4 font-medium outline-none focus-visible:ring-2 focus-visible:ring-ink"
                >
                  <RefreshCw className="h-4 w-4" aria-hidden /> {t("retry")}
                </button>
              </div>
            )}
          </div>

          <div className="shrink-0 rounded-b-[2rem] bg-white p-3">
            <button
              type="button"
              onClick={() => setReady((v) => !v)}
              aria-expanded={ready}
              aria-controls="gallo-chatbot-ready"
              className="mx-auto flex min-h-9 items-center gap-1.5 rounded-full px-4 text-sm font-semibold outline-none transition-colors hover:bg-cream focus-visible:ring-2 focus-visible:ring-ink"
            >
              {t("ready")}
              <ChevronDown className={cn("h-4 w-4 transition-transform duration-300", !ready && "rotate-180")} aria-hidden />
            </button>
            <div
              id="gallo-chatbot-ready"
              inert={!ready}
              className={cn(
                "grid transition-[grid-template-rows,opacity] duration-300 ease-out",
                ready ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0",
              )}
            >
              <div className="overflow-hidden">
                <div className="flex flex-wrap justify-center gap-1.5 px-0.5 pb-2.5 pt-1.5">
                  {suggestions.map((s) => (
                    <button
                      key={s}
                      type="button"
                      disabled={loading}
                      onClick={() => void send(s)}
                      className="min-h-10 rounded-full bg-cream px-4 text-sm font-medium outline-none transition-colors hover:bg-sun focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ink disabled:opacity-60"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            </div>
            <form
              onSubmit={onSubmit}
              className="flex items-end gap-2 rounded-[1.75rem] bg-cream p-1.5 pl-5 focus-within:ring-2 focus-within:ring-dusk"
            >
              <label htmlFor="gallo-chatbot-input" className="sr-only">
                {t("placeholder")}
              </label>
              <textarea
                id="gallo-chatbot-input"
                ref={inputRef}
                rows={1}
                value={input}
                maxLength={MAX_INPUT}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    void send(input);
                  }
                }}
                placeholder={t("placeholder")}
                className="max-h-28 min-w-0 flex-1 resize-none bg-transparent py-2.5 text-base outline-none placeholder:text-ink/60"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                aria-label={t("send")}
                className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-coral outline-none transition-transform hover:scale-105 focus-visible:ring-2 focus-visible:ring-ink disabled:opacity-50"
              >
                <ArrowUp className="h-5 w-5" aria-hidden />
              </button>
            </form>
            <p className="mt-2 px-2 text-center text-xs text-ink/70">{t("disclaimer")}</p>
          </div>
        </div>
      )}

      <button
        ref={launcherRef}
        type="button"
        onClick={() => setOpen((v) => !v)}
        onPointerEnter={() => setCrow((n) => n + 1)}
        aria-label={open ? t("close") : t("launcherLabel")}
        aria-expanded={open}
        aria-controls="gallo-chatbot-panel"
        className={cn(
          "group/launch relative grid place-items-center rounded-full outline-none focus-visible:ring-4 focus-visible:ring-dusk focus-visible:ring-offset-4",
          open ? "h-14 w-14 bg-ink text-cream" : "h-[4.6rem] w-[4.6rem] sm:h-[5.75rem] sm:w-[5.75rem]",
        )}
      >
        {open ? (
          <X className="h-6 w-6" aria-hidden />
        ) : (
          <>
            <span className="absolute inset-0 rounded-full border-[3px] border-white bg-[radial-gradient(circle_at_50%_110%,#ffcc6b,#ff993d_30%,#ff5b3a_58%,#6a3df0)] shadow-[0_1rem_2.25rem_-0.6rem_rgba(23,13,31,0.6)]" />
            {/* The disc is a circle of radius 200 around (700, 400) in the drawing. */}
            <Rooster
              scene="button"
              crow={crow}
              className="!absolute left-[-35%] top-[-57.5%] w-[170%] origin-[50%_66%] transition-transform duration-500 ease-[cubic-bezier(.3,1.6,.5,1)] group-hover/launch:scale-[1.07]"
            />
            <span
              aria-hidden
              className="gallo-say pointer-events-none absolute bottom-[55%] right-[108%] whitespace-nowrap rounded-[1.2rem_1.2rem_0.3rem_1.2rem] bg-white px-4 py-2.5 text-sm font-semibold text-ink shadow-xl group-hover/launch:!animate-none group-hover/launch:!opacity-100"
            >
              {t("waveHello")}
            </span>
          </>
        )}
      </button>
    </div>
  );
}
