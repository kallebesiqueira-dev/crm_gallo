"use client";

import { useEffect, useRef, useState, type ComponentType } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { api } from "@/lib/api";
import { getToken } from "@/lib/auth";
import { useCurrentUser, useToday } from "@/lib/use-dashboard";
import {
  Building2,
  CreditCard,
  Download,
  FileSignature,
  FileText,
  Files,
  Gauge,
  LayoutDashboard,
  MessagesSquare,
  Package,
  PanelLeftClose,
  PanelLeftOpen,
  ScrollText,
  Settings,
  Target,
  Trash2,
  Upload,
  Users,
  Users2,
  Workflow,
  CalendarClock,
  ChevronRight,
  type LucideIcon,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { WhatsAppIcon } from "@/components/whatsapp-icon";

/**
 * App navigation: who you are, the sections, and your plan at the bottom.
 * The sidebar and the phone drawer share every piece.
 */
type NavItem = { href: string; label: string; icon: LucideIcon | ComponentType<{ className?: string }> };

const DASHBOARD_ITEM: NavItem = { href: "dashboard", label: "dashboard", icon: LayoutDashboard };

const NAV_GROUPS: { label: string; items: NavItem[] }[] = [
  {
    label: "Vendite",
    items: [
      { href: "leads", label: "leads", icon: Target },
      { href: "pipeline", label: "pipeline", icon: Workflow },
      { href: "quotes", label: "quotes", icon: FileText },
      { href: "contracts", label: "contracts", icon: FileSignature },
      { href: "products", label: "products", icon: Package },
      { href: "documents", label: "documents", icon: Files },
    ],
  },
  {
    label: "Clienti",
    items: [
      { href: "customers", label: "customers", icon: Users },
      { href: "companies", label: "companies", icon: Building2 },
    ],
  },
  {
    label: "Lavoro",
    items: [
      { href: "hoje", label: "hoje", icon: CalendarClock },
      { href: "tasks", label: "tasks", icon: MessagesSquare },
      { href: "inbox", label: "inbox", icon: WhatsAppIcon },
    ],
  },
  {
    label: "Crescita",
    items: [
      { href: "imports", label: "imports", icon: Upload },
      { href: "exports", label: "exports", icon: Download },
    ],
  },
  {
    label: "Gestione",
    items: [
      { href: "performance", label: "performance", icon: Gauge },
      { href: "billing", label: "billing", icon: CreditCard },
      { href: "audit", label: "audit", icon: ScrollText },
    ],
  },
  {
    label: "Sistema",
    items: [
      { href: "teams", label: "teams", icon: Users2 },
      { href: "settings", label: "settings", icon: Settings },
      { href: "trash", label: "trash", icon: Trash2 },
    ],
  },
];

/** Every section in one list, for the search box. */
export const NAV: NavItem[] = [DASHBOARD_ITEM, ...NAV_GROUPS.flatMap((g) => g.items)];

const STORAGE_KEY = "gallo-sidebar-collapsed";

/** The company you are working in, under the rooster. */
export function NavBrand({ collapsed = false }: { collapsed?: boolean }) {
  const locale = useLocale();
  const user = useCurrentUser().data;
  const orgs = useQuery({
    queryKey: ["my-orgs"],
    queryFn: () => api.listMyOrgs(getToken() as string),
    staleTime: 5 * 60_000,
  }).data;
  const org = (orgs?.find((o) => o.organization.id === user?.last_active_org_id) ?? orgs?.[0])?.organization;
  return (
    <Link
      href={`/${locale}/dashboard`}
      aria-label={org?.name ?? "Gallo CRM"}
      className="flex min-w-0 items-center gap-3 rounded-2xl outline-none focus-visible:ring-2 focus-visible:ring-ring"
    >
      <Image src="/landing/logo.webp" alt="" width={88} height={88} className="h-11 w-11 shrink-0 rounded-full" />
      {!collapsed && (
        <span className="min-w-0">
          <span className="block truncate font-display text-lg font-semibold leading-tight tracking-tight">
            {org?.name ?? "\u00A0"}
          </span>
          <span className="block text-xs font-medium tracking-wide text-muted-foreground">Gallo CRM</span>
        </span>
      )}
    </Link>
  );
}

/** Every section, with the open one marked by a bar at the edge. */
export function NavSections({ collapsed = false, onNavigate }: { collapsed?: boolean; onNavigate?: () => void }) {
  const pathname = usePathname();
  const locale = useLocale();
  const t = useTranslations("nav");
  const day = useToday().data;
  const waiting = day
    ? day.overdue_deals.length +
      day.today_deals.length +
      day.no_action_deals.length +
      day.overdue_tasks.length +
      day.today_tasks.length
    : 0;

  const nav = useRef<HTMLElement>(null);
  useEffect(() => {
    nav.current?.querySelector("[aria-current]")?.scrollIntoView({ block: "nearest" });
  }, [pathname]);

  function item({ href, label, icon: Icon }: NavItem) {
    const full = `/${locale}/${href}`;
    const active = pathname === full || pathname?.startsWith(`${full}/`);
    const badge = href === "hoje" ? waiting : 0;
    return (
      <li key={href} className="relative">
        {active && (
          <span aria-hidden className="absolute -left-3 top-1/2 h-6 w-1 -translate-y-1/2 rounded-r-full bg-coral" />
        )}
        <Link
          href={full}
          onClick={onNavigate}
          title={collapsed ? t(label) : undefined}
          aria-label={collapsed ? t(label) : undefined}
          aria-current={active ? "page" : undefined}
          className={cn(
            "flex h-11 items-center gap-3 rounded-2xl text-base outline-none transition-colors focus-visible:ring-2 focus-visible:ring-ring",
            collapsed ? "justify-center" : "px-3",
            active
              ? "bg-accent font-semibold text-foreground"
              : "font-medium text-muted-foreground hover:bg-accent/60 hover:text-foreground",
          )}
        >
          <span className="relative">
            <Icon className={cn("h-5 w-5 shrink-0", active && "text-primary")} />
            {collapsed && badge > 0 && (
              <span className="absolute -right-1 -top-1 h-2.5 w-2.5 rounded-full border-2 border-card bg-coral" />
            )}
          </span>
          {!collapsed && <span className="truncate">{t(label)}</span>}
          {!collapsed && badge > 0 && (
            <span className="ml-auto grid h-6 min-w-6 place-items-center rounded-full bg-sun px-1.5 text-xs font-bold tabular-nums text-ink">
              {badge > 99 ? "99+" : badge}
            </span>
          )}
        </Link>
      </li>
    );
  }

  return (
    <nav ref={nav} className="min-h-0 scroll-py-12 flex-1 overflow-y-auto overscroll-contain px-3 pb-4 [scrollbar-color:hsl(var(--border))_transparent] [scrollbar-width:thin]">
      <ul>{item(DASHBOARD_ITEM)}</ul>
      {NAV_GROUPS.map((group) => (
        <div key={group.label}>
          {collapsed ? (
            <div className="mx-3 my-2 h-px bg-border" />
          ) : (
            <h2 className="px-3 pb-1 pt-4 text-sm font-medium text-muted-foreground">
              {t(`groups.${group.label.toLowerCase()}`)}
            </h2>
          )}
          <ul className="space-y-0.5">{group.items.map(item)}</ul>
        </div>
      ))}
    </nav>
  );
}

const PLAN_NAME = { free: "Free", standard: "Standard", business: "Business", premium: "Premium" };

/** Your plan, on a piece of sunrise. The golden egg is for whoever pays. */
export function NavPlan({ collapsed = false, onNavigate }: { collapsed?: boolean; onNavigate?: () => void }) {
  const locale = useLocale();
  const t = useTranslations("nav");
  const plan = useQuery({
    queryKey: ["billing-me"],
    queryFn: () => api.billingMe(getToken() as string),
    staleTime: 60_000,
  }).data?.plan;
  if (!plan) return <div className={cn("shrink-0", collapsed ? "h-14" : "h-[4.75rem]")} />;
  const name = t("plan", { plan: PLAN_NAME[plan] });
  return (
    <Link
      href={`/${locale}/billing`}
      onClick={onNavigate}
      aria-label={`${name}. ${t("managePlan")}`}
      className={cn(
        "group relative isolate flex shrink-0 items-center overflow-hidden rounded-3xl bg-ink text-cream outline-none transition-transform hover:scale-[1.02] focus-visible:ring-4 focus-visible:ring-ring",
        collapsed ? "h-14 justify-center" : "h-[4.75rem] gap-2 pl-[4.5rem] pr-4",
      )}
    >
      <span
        aria-hidden
        className="absolute inset-0 -z-10 bg-[radial-gradient(9rem_7rem_at_2.25rem_120%,#ffb23e_0%,#ff5b3a_38%,#6a3df0_72%,transparent_100%)] opacity-95"
      />
      <Image
        src={plan === "free" ? "/landing/pearl.webp" : "/landing/egg.webp"}
        alt=""
        width={88}
        height={113}
        className={cn(
          "w-auto transition-transform duration-500 group-hover:-rotate-12",
          collapsed ? "h-10" : "absolute left-3.5 top-1/2 h-14 -translate-y-1/2",
        )}
      />
      {!collapsed && (
        <>
          <span className="min-w-0 flex-1">
            <span className="block truncate font-display text-base font-semibold leading-tight tracking-tight">{name}</span>
            <span className="block truncate text-sm text-cream/90">{t("managePlan")}</span>
          </span>
          <ChevronRight className="h-5 w-5 shrink-0 transition-transform group-hover:translate-x-1" aria-hidden />
        </>
      )}
    </Link>
  );
}

export function Sidebar() {
  const t = useTranslations("app");
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    try {
      setCollapsed(localStorage.getItem(STORAGE_KEY) === "1");
    } catch {
      /* storage blocked: stay open */
    }
  }, []);

  function toggle() {
    const next = !collapsed;
    setCollapsed(next);
    try {
      localStorage.setItem(STORAGE_KEY, next ? "1" : "0");
    } catch {
      /* storage blocked: the choice lasts until reload */
    }
  }
  const label = collapsed ? t("expandSidebar") : t("collapseSidebar");
  const Toggle = collapsed ? PanelLeftOpen : PanelLeftClose;

  return (
    <aside
      data-tour="nav"
      className={cn(
        "sticky top-3 my-3 ml-3 hidden h-[calc(100dvh-1.5rem)] shrink-0 flex-col rounded-[2rem] bg-card transition-[width] duration-300 ease-in-out md:flex",
        collapsed ? "w-[4.75rem]" : "w-64",
      )}
    >
      <div className={cn("flex items-center gap-1 p-4 pb-3", collapsed ? "flex-col gap-2" : "justify-between")}>
        <NavBrand collapsed={collapsed} />
        <button
          type="button"
          onClick={toggle}
          aria-label={label}
          title={label}
          className="grid h-9 w-9 shrink-0 place-items-center rounded-full text-muted-foreground outline-none transition-colors hover:bg-accent hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring"
        >
          <Toggle className="h-5 w-5" aria-hidden />
        </button>
      </div>
      <NavSections collapsed={collapsed} />
      <div className="p-2.5 pt-0">
        <NavPlan collapsed={collapsed} />
      </div>
    </aside>
  );
}
