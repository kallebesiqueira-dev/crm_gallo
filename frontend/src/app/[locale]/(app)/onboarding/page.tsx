"use client";

import { useEffect, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { CheckCircle2, ChevronRight, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/components/toast-provider";
import { api, ApiError, type OnboardingTemplate } from "@/lib/api";

export default function OnboardingPage() {
  const t = useTranslations("onboarding");
  const tw = useTranslations("onboarding.wizard");
  const locale = useLocale();
  const toast = useToast();

  const [templates, setTemplates] = useState<OnboardingTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [applying, setApplying] = useState<string | null>(null);
  const [applied, setApplied] = useState<Set<string>>(new Set());

  useEffect(() => {
    api.listOnboardingTemplates()
      .then(setTemplates)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  async function apply(slug: string) {
    if (applying) return;
    setApplying(slug);
    try {
      await api.applyOnboardingTemplate(slug);
      setApplied((prev) => new Set(prev).add(slug));
      toast(tw("applied"), "success");
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setApplied((prev) => new Set(prev).add(slug));
        toast(tw("alreadyApplied"));
      } else {
        toast((e as Error).message, "error");
      }
    } finally {
      setApplying(null);
    }
  }

  if (loading) {
    return (
      <div className="grid place-items-center py-20">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{tw("title")}</h1>
        <p className="mt-1 text-muted-foreground">{tw("subtitle")}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {templates.map((tpl) => {
          const isApplied = applied.has(tpl.slug);
          const isBusy = applying === tpl.slug;
          return (
            <Card key={tpl.slug} className="flex flex-col">
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between gap-2">
                  <CardTitle>
                    {tw(`sectors.${tpl.slug}` as Parameters<typeof tw>[0]) ?? tpl.name}
                  </CardTitle>
                  {isApplied && <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />}
                </div>
                <p className="text-xs text-muted-foreground">
                  {tpl.stages.length} {tw("stages")}
                </p>
              </CardHeader>
              <CardContent className="flex flex-1 flex-col justify-between gap-5">
                <div className="flex flex-wrap gap-1.5">
                  {tpl.stages.map((s) => (
                    <Badge
                      key={s.slug}
                      variant={s.is_won ? "default" : s.is_lost ? "danger" : "secondary"}
                      className="text-xs"
                    >
                      {tw.has(`stageNames.${s.slug}`) ? tw(`stageNames.${s.slug}`) : s.name}
                    </Badge>
                  ))}
                </div>
                <Button
                  size="sm"
                  variant={isApplied ? "outline" : "default"}
                  disabled={isBusy || isApplied}
                  onClick={() => apply(tpl.slug)}
                  className="w-full"
                >
                  {isBusy ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : isApplied ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  ) : (
                    <ChevronRight className="h-4 w-4" />
                  )}
                  {isApplied ? tw("applied") : tw("apply")}
                </Button>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <div className="flex justify-end">
        <Button variant="ghost" asChild>
          <a href={`/${locale}/pipeline`}>{t("dismiss")}</a>
        </Button>
      </div>
    </div>
  );
}
