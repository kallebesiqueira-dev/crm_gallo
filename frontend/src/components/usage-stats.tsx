"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { useConsent } from "@/lib/consent";

const KEY = process.env.NEXT_PUBLIC_POSTHOG_KEY;
// EU cloud by default. NEXT_PUBLIC_POSTHOG_HOST points it elsewhere.
const HOST = process.env.NEXT_PUBLIC_POSTHOG_HOST || "https://eu.i.posthog.com";

let started = false;

/**
 * Usage statistics (PostHog). The library is downloaded only when there is a
 * key and the visitor said yes; taking the yes back stops it and clears what
 * it stored.
 */
export function UsageStats() {
  const allowed = useConsent() === "all";
  const pathname = usePathname();

  useEffect(() => {
    if (!KEY || (!allowed && !started)) return;
    let gone = false;
    void import("posthog-js").then(({ default: posthog }) => {
      if (gone) return;
      if (!allowed) {
        posthog.opt_out_capturing();
        posthog.reset();
        return;
      }
      if (started) {
        if (posthog.has_opted_out_capturing()) posthog.opt_in_capturing();
      } else {
        started = true;
        // Pages are counted here, on each change of route. No survey pop-ups.
        posthog.init(KEY, {
          api_host: HOST,
          capture_pageview: false,
          capture_pageleave: true,
          persistence: "localStorage+cookie",
          disable_surveys: true,
        });
      }
      posthog.capture("$pageview", { $current_url: window.location.href });
    });
    return () => {
      gone = true;
    };
  }, [allowed, pathname]);

  return null;
}
