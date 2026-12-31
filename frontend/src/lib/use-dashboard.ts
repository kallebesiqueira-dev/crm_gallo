"use client";

/**
 * TanStack Query hooks for the Dashboard. All reads (the page mutates nothing):
 * the headline stats plus three small previews. Each preview is best-effort —
 * a failure resolves to an empty list rather than blocking the page.
 */

import { useQuery } from "@tanstack/react-query";
import { api, type Company, type DashboardStats, type HojeResponse, type Quote, type Task, type User } from "@/lib/api";
import { getToken } from "@/lib/auth";

// Deals, tasks and quotes change on other screens, so every visit asks again
// (the last answer stays on screen meanwhile, and the server caches the sums).
const ON_EVERY_VISIT = { staleTime: 0 };

/** Headline KPIs (server-cached ~60s). Drives the page's loading/error state. */
export function useDashboardStats() {
  const token = getToken();
  return useQuery<DashboardStats>({
    queryKey: ["dashboard", "stats"],
    ...ON_EVERY_VISIT,
    enabled: !!token,
    queryFn: () => api.stats(token as string),
  });
}

/** The current user's tasks (open-task widget). */
export function useMyTasks() {
  const token = getToken();
  return useQuery<Task[]>({
    queryKey: ["dashboard", "my-tasks"],
    ...ON_EVERY_VISIT,
    enabled: !!token,
    queryFn: () => api.listTasks(token as string, { mine: true }),
  });
}

/** A short companies preview list. */
export function useCompaniesPreview() {
  const token = getToken();
  return useQuery<Company[]>({
    queryKey: ["dashboard", "companies-preview"],
    ...ON_EVERY_VISIT,
    enabled: !!token,
    queryFn: async () => (await api.listCompanies(token as string, { limit: 8 })).items,
  });
}

/** A short quotes preview list. */
export function useQuotesPreview() {
  const token = getToken();
  return useQuery<Quote[]>({
    queryKey: ["dashboard", "quotes-preview"],
    ...ON_EVERY_VISIT,
    enabled: !!token,
    queryFn: async () => (await api.listQuotes(token as string, { limit: 5 })).items,
  });
}

/** Who is signed in (for the greeting). */
export function useCurrentUser() {
  const token = getToken();
  return useQuery<User>({
    queryKey: ["me"],
    enabled: !!token,
    queryFn: () => api.me(token as string),
  });
}

/** Follow-ups and tasks that are due. */
export function useToday() {
  const token = getToken();
  return useQuery<HojeResponse>({
    queryKey: ["dashboard", "today"],
    ...ON_EVERY_VISIT,
    enabled: !!token,
    queryFn: () => api.getHoje(token as string),
  });
}
