"use client";

import type { ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { CreditCard, Globe, HelpCircle, LogOut, Settings, Users2, type LucideIcon } from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@radix-ui/react-dropdown-menu";
import { AvatarUpload } from "@/components/avatar-upload";
import { EntityAvatar } from "@/components/entity-avatar";
import { PlanBadge } from "@/components/plan-badge";
import { ThemeToggle } from "@/components/theme-toggle";
import type { PlanId, User } from "@/lib/api";
import { cn } from "@/lib/utils";

/** Tail to head: each piece is shorter, thicker and stronger. */
const SNAKE = [
  { length: 46, width: 1.2, opacity: 0.25 },
  { length: 34, width: 1.9, opacity: 0.4 },
  { length: 22, width: 2.6, opacity: 0.65 },
  { length: 9, width: 3.4, opacity: 1 },
];

/** The photo in the corner. Opens your name, your settings and the way out. */
export function UserMenu({
  user,
  plan,
  onHelp,
  onLogout,
}: {
  user: User;
  plan?: PlanId;
  onHelp: () => void;
  onLogout: () => void;
}) {
  const t = useTranslations("nav");
  const tAuth = useTranslations("auth");
  const locale = useLocale();
  const router = useRouter();
  const name = user.full_name || user.email;
  const initials = name
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  const go = (path: string) => () => router.push(`/${locale}${path}`);

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <button
          type="button"
          aria-label={name}
          className="relative grid h-12 w-12 shrink-0 place-items-center rounded-full outline-none transition-transform hover:scale-105 focus-visible:ring-2 focus-visible:ring-ring active:scale-95"
        >
          <svg
            viewBox="0 0 48 48"
            aria-hidden
            className="gallo-snake pointer-events-none absolute inset-0 h-full w-full fill-none stroke-coral dark:stroke-sun"
          >
            {SNAKE.map((s) => (
              <circle
                key={s.length}
                cx="24"
                cy="24"
                r="21.6"
                pathLength={100}
                strokeLinecap="round"
                strokeDasharray={`${s.length} ${100 - s.length}`}
                strokeDashoffset={s.length}
                strokeWidth={s.width}
                opacity={s.opacity}
              />
            ))}
          </svg>
          <EntityAvatar entityType="user" entityId={user.id} fallback={initials} size={37} />
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent
        align="end"
        sideOffset={10}
        className="gallo-pop z-50 w-[min(18rem,calc(100vw-1.5rem))] rounded-[1.75rem] bg-popover p-2 text-popover-foreground shadow-[0_1.5rem_3.5rem_-1rem_rgba(23,13,31,0.45)] ring-1 ring-border"
      >
        <div className="flex items-center gap-3 px-2 pb-3 pt-2">
          <AvatarUpload entityType="user" entityId={user.id} fallback={initials} size={52} />
          <div className="min-w-0 flex-1">
            <p className="truncate font-display text-lg font-semibold leading-tight tracking-tight">{name}</p>
            <p className="truncate text-sm text-muted-foreground">{user.email}</p>
            {plan && (
              <div className="mt-1.5">
                <PlanBadge plan={plan} />
              </div>
            )}
          </div>
        </div>
        <Item icon={Settings} onSelect={go("/settings")}>
          {t("settings")}
        </Item>
        <Item icon={Users2} onSelect={go("/teams")}>
          {t("teams")}
        </Item>
        <Item icon={CreditCard} onSelect={go("/billing")}>
          {t("billing")}
        </Item>
        <ThemeToggle variant="menu" />
        <div className="mx-3 my-1.5 h-px bg-border" role="separator" />
        <Item icon={HelpCircle} onSelect={onHelp}>
          {t("help")}
        </Item>
        <Item icon={Globe} onSelect={go("")}>
          {t("site")}
        </Item>
        <Item icon={LogOut} onSelect={onLogout} danger>
          {tAuth("logout")}
        </Item>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function Item({
  icon: Icon,
  onSelect,
  danger,
  children,
}: {
  icon: LucideIcon;
  onSelect: () => void;
  danger?: boolean;
  children: ReactNode;
}) {
  return (
    <DropdownMenuItem
      onSelect={onSelect}
      className={cn(
        "flex h-11 cursor-pointer items-center gap-3 rounded-2xl px-3 text-base outline-none data-[highlighted]:bg-accent",
        danger && "text-destructive",
      )}
    >
      <Icon className={cn("h-5 w-5 shrink-0", !danger && "text-muted-foreground")} aria-hidden />
      {children}
    </DropdownMenuItem>
  );
}
