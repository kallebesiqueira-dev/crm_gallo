import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/**
 * A calendar day ("2027-01-18") as a local Date. `new Date("2027-01-18")` is
 * midnight UTC, which is still the day before anywhere west of Greenwich.
 */
export function dayDate(day: string): Date {
  return new Date(`${day.slice(0, 10)}T12:00:00`);
}

/** True once a calendar day is over where the user is. Today is not past. */
export function isPastDay(day: string, now = new Date()): boolean {
  return day.slice(0, 10) < now.toLocaleDateString("sv");
}

/** Browsers have no Romansh number data; Swiss German formats the same way. */
export function numberLocale(locale: string): string {
  return locale === "rm" ? "de-CH" : locale;
}

export function money(value: number, currency: string, locale: string, digits = 2): string {
  return new Intl.NumberFormat(numberLocale(locale), {
    style: "currency",
    currency,
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

/** Date and time without seconds, short enough for a row in a list. */
export function dateTime(iso: string, locale: string): string {
  return new Date(iso).toLocaleString(numberLocale(locale), { dateStyle: "medium", timeStyle: "short" });
}
