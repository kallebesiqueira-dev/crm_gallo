import localFont from "next/font/local";
import { NextIntlClientProvider } from "next-intl";
import { getMessages, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { ThemeProvider } from "@/components/theme-provider";
import { CookieNotice } from "@/components/cookie-notice";
import { QueryProvider } from "@/components/query-provider";
import { SentryBoot } from "@/sentry/sentry-boot";
import { ToastProvider } from "@/components/toast-provider";
import { UsageStats } from "@/components/usage-stats";
import { locales, type Locale } from "@/i18n/config";

// Served from the repository, so a build never waits on Google Fonts.
const instrument = localFont({
  src: "../../fonts/instrument-sans.woff2",
  weight: "400 700",
  display: "swap",
  variable: "--font-instrument",
});

const display = localFont({
  src: "../../fonts/funnel-display.woff2",
  weight: "300 800",
  display: "swap",
  variable: "--font-display",
});

export function generateStaticParams() {
  return locales.map((locale) => ({ locale }));
}

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!locales.includes(locale as Locale)) notFound();
  setRequestLocale(locale);
  const messages = await getMessages();

  return (
    <html lang={locale} className={`${instrument.variable} ${display.variable}`} suppressHydrationWarning>
      <body>
        <SentryBoot />
        <NextIntlClientProvider locale={locale} messages={messages}>
          <ThemeProvider attribute="class" defaultTheme="system" enableSystem>
            <ToastProvider>
              <QueryProvider>
                {children}
              </QueryProvider>
              <CookieNotice />
              <UsageStats />
            </ToastProvider>
          </ThemeProvider>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
