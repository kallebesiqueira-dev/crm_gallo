import { useSyncExternalStore } from "react";

/**
 * What the visitor allowed. "all" adds usage statistics to the essentials.
 * Kept in one first-party cookie for six months; until there is an answer,
 * nothing optional runs.
 */
export type Consent = "all" | "essential";

const NAME = "gallo_consent";
const SIX_MONTHS = 60 * 60 * 24 * 180;
const listeners = new Set<() => void>();
let asking = false;

export function readConsent(): Consent | null {
  const value = document.cookie.split("; ").find((part) => part.startsWith(`${NAME}=`))?.split("=")[1];
  return value === "all" || value === "essential" ? value : null;
}

export function saveConsent(value: Consent) {
  const secure = location.protocol === "https:" ? "; Secure" : "";
  document.cookie = `${NAME}=${value}; Path=/; Max-Age=${SIX_MONTHS}; SameSite=Lax${secure}`;
  asking = false;
  listeners.forEach((run) => run());
}

/** Opens the choices again, from the cookie policy. */
export function askConsent() {
  asking = true;
  listeners.forEach((run) => run());
}

function subscribe(run: () => void) {
  listeners.add(run);
  return () => void listeners.delete(run);
}

/** `undefined` on the server, before the cookie can be read. */
export function useConsent(): Consent | null | undefined {
  return useSyncExternalStore(subscribe, readConsent, () => undefined);
}

export function useConsentAsked(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => asking,
    () => false,
  );
}
