"use client";

import { use, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import {
  Check,
  Download,
  FileSignature,
  FileText,
  Loader2,
  Pencil,
  RotateCcw,
  Send,
  Trash2,
  X,
} from "lucide-react";
import { Notice } from "@/components/notice";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { useConfirm } from "@/components/confirm-dialog";
import { SignaturePanel } from "@/components/signature-panel";
import { PageSpinner } from "@/components/page-spinner";
import { api, type DocumentTemplate, type FileAttachment, type Quote } from "@/lib/api";
import { getToken } from "@/lib/auth";
import { money } from "@/lib/utils";
import { STATUS_VARIANT } from "../status";

export default function QuoteDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useTranslations("quotes");
  const tCommon = useTranslations("common");
  const tTpl = useTranslations("documentTemplates");
  const locale = useLocale();
  const router = useRouter();
  const confirm = useConfirm();

  const [quote, setQuote] = useState<Quote | null>(null);
  const [docs, setDocs] = useState<FileAttachment[]>([]);
  const [templates, setTemplates] = useState<DocumentTemplate[]>([]);
  const [selectedTemplate, setSelectedTemplate] = useState("");
  const [busy, setBusy] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pollTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const amount = (n: number) => money(n, quote?.currency ?? "EUR", locale);

  const loadDocs = useCallback(async () => {
    try {
      setDocs(await api.listAttachments("quote", id));
    } catch {
      /* non-fatal */
    }
  }, [id]);

  useEffect(() => {
    const token = getToken();
    if (!token) return;
    api.getQuote(token, id).then(setQuote).catch((e) => setError(String(e)));
    loadDocs();
    api.listDocumentTemplates(token).then(setTemplates).catch(() => {});
    return () => {
      if (pollTimer.current) clearTimeout(pollTimer.current);
    };
  }, [id, loadDocs]);

  async function act(fn: () => Promise<Quote>) {
    setBusy(true);
    setError(null);
    try {
      setQuote(await fn());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete() {
    const ok = await confirm({
      title: t("confirmDelete"),
      tone: "danger",
      confirmLabel: tCommon("delete"),
    });
    if (!ok) return;
    const token = getToken();
    if (!token) return;
    try {
      await api.deleteQuote(token, id);
      router.push(`/${locale}/quotes`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    }
  }

  async function handleResend() {
    const token = getToken();
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const fresh = await api.resendQuote(token, id);
      router.push(`/${locale}/quotes/${fresh.id}/edit`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
      setBusy(false);
    }
  }

  async function handleCreateContract() {
    const token = getToken();
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const contract = await api.createContractFromQuote(
        token,
        id,
        selectedTemplate || undefined,
      );
      router.push(`/${locale}/contracts/${contract.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
      setBusy(false);
    }
  }

  async function generatePdf() {
    const token = getToken();
    if (!token) return;
    setGenerating(true);
    setError(null);
    const before = docs.length;
    try {
      const { download_url } = await api.generateQuotePdf(token, id);
      if (download_url) {
        await api.downloadPdf(download_url, `${quote?.number ?? id}.pdf`, locale);
        setGenerating(false);
        return;
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
      setGenerating(false);
      return;
    }
    // Poll the attachments list until the rendered PDF shows up. The worker
    // render + R2 upload usually lands in well under 30s, but we allow a 60s
    // window (20 × 3s) so a cold worker or a busy queue doesn't make the
    // spinner give up before the PDF appears.
    let tries = 0;
    const poll = async () => {
      tries += 1;
      const current = await api.listAttachments("quote", id);
      if (current.length > before) {
        setDocs(current);
        setGenerating(false);
        return;
      }
      if (tries >= 20) {
        setDocs(current);
        setGenerating(false);
        setError(t("pdfPending"));
        return;
      }
      pollTimer.current = setTimeout(poll, 3000);
    };
    pollTimer.current = setTimeout(poll, 3000);
  }

  async function download(doc: FileAttachment) {
    try {
      const { url } = await api.attachmentDownloadUrl(doc.id);
      window.location.href = url;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    }
  }

  if (error && !quote) return <Notice>{error}</Notice>;
  if (!quote) return <PageSpinner />;

  const isDraft = quote.status === "draft";
  const isSent = quote.status === "sent";
  const isAccepted = quote.status === "accepted";
  const canResend = quote.status !== "draft";

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">{quote.title}</h1>
            <Badge variant={STATUS_VARIANT[quote.status]}>{t(`statuses.${quote.status}`)}</Badge>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            {quote.number} · {t("version", { n: quote.version })}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {isDraft && (
            <>
              <Button asChild size="sm" variant="outline">
                <Link href={`/${locale}/quotes/${quote.id}/edit`}>
                  <Pencil className="h-4 w-4" />
                  {tCommon("edit")}
                </Link>
              </Button>
              <Button
                size="sm"
                disabled={busy}
                onClick={() => act(() => api.sendQuote(getToken()!, id))}
              >
                <Send className="h-4 w-4" />
                {t("send")}
              </Button>
              <Button size="sm" variant="danger" disabled={busy} onClick={handleDelete}>
                <Trash2 className="h-4 w-4" />
                {tCommon("delete")}
              </Button>
            </>
          )}
          {isSent && (
            <>
              <Button
                size="sm"
                disabled={busy}
                onClick={() => act(() => api.acceptQuote(getToken()!, id))}
              >
                <Check className="h-4 w-4" />
                {t("accept")}
              </Button>
              <Button
                size="sm"
                variant="danger"
                disabled={busy}
                onClick={() => act(() => api.declineQuote(getToken()!, id))}
              >
                <X className="h-4 w-4" />
                {t("decline")}
              </Button>
            </>
          )}
          {isAccepted && (
            <>
              {templates.length > 0 && (
                <Select
                  aria-label={tTpl("chooseTemplate")}
                  value={selectedTemplate}
                  onChange={(e) => setSelectedTemplate(e.target.value)}
                  className="w-auto"
                >
                  <option value="">{tTpl("noTemplate")}</option>
                  {templates.map((tpl) => (
                    <option key={tpl.id} value={tpl.id}>
                      {tpl.name}
                    </option>
                  ))}
                </Select>
              )}
              <Button size="sm" disabled={busy} onClick={handleCreateContract}>
                <FileSignature className="h-4 w-4" />
                {t("createContract")}
              </Button>
            </>
          )}
          {canResend && (
            <Button size="sm" variant="outline" disabled={busy} onClick={handleResend}>
              <RotateCcw className="h-4 w-4" />
              {t("resend")}
            </Button>
          )}
        </div>
      </div>

      {error && <Notice>{error}</Notice>}

      {quote.superseded_by && (
        <Card>
          <CardContent className="py-3 text-sm text-muted-foreground">
            {t("supersededBy")}{" "}
            <Link
              href={`/${locale}/quotes/${quote.superseded_by}`}
              className="font-medium text-primary hover:underline"
            >
              →
            </Link>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-xs text-muted-foreground">
                <th className="px-4 py-3 sm:px-6 text-left font-medium">{t("lineDescription")}</th>
                <th className="px-4 py-3 sm:px-6 text-right font-medium">{t("quantity")}</th>
                <th className="px-4 py-3 sm:px-6 text-right font-medium">{t("unitPrice")}</th>
                <th className="px-4 py-3 sm:px-6 text-right font-medium">{t("lineTotal")}</th>
              </tr>
            </thead>
            <tbody>
              {quote.line_items.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center text-muted-foreground">
                    {t("noLines")}
                  </td>
                </tr>
              ) : (
                quote.line_items.map((li) => (
                  <tr key={li.id} className="border-b last:border-0">
                    <td className="px-4 py-3 sm:px-6">{li.description}</td>
                    <td className="px-4 py-3 sm:px-6 text-right tabular-nums">{li.quantity}</td>
                    <td className="px-4 py-3 sm:px-6 text-right tabular-nums">{amount(li.unit_price)}</td>
                    <td className="px-4 py-3 sm:px-6 text-right tabular-nums">{amount(li.line_total)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
          <div className="ml-auto max-w-xs space-y-1.5 px-4 py-5 text-sm sm:px-6">
            <div className="flex justify-between">
              <span className="text-muted-foreground">{t("subtotal")}</span>
              <span className="tabular-nums">{amount(quote.subtotal)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">
                {t("tax")} ({quote.tax_rate}%)
              </span>
              <span className="tabular-nums">{amount(quote.tax_amount)}</span>
            </div>
            <div className="flex justify-between border-t pt-2 text-base font-semibold">
              <span>{t("total")}</span>
              <span className="tabular-nums">{amount(quote.total)}</span>
            </div>
          </div>
        </CardContent>
      </Card>

      {quote.notes && (
        <Card>
          <CardHeader>
            <CardTitle>{t("notes")}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="whitespace-pre-wrap text-sm">{quote.notes}</p>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>{t("documents")}</CardTitle>
            <Button size="sm" variant="outline" disabled={generating} onClick={generatePdf}>
              {generating ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <FileText className="h-4 w-4" />
              )}
              {generating ? t("generating") : t("generatePdf")}
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {docs.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t("noDocuments")}</p>
          ) : (
            <ul className="divide-y overflow-hidden rounded-2xl border">
              {docs.map((doc) => (
                <li key={doc.id} className="flex items-center gap-3 px-3 py-2 text-sm">
                  <FileText className="h-4 w-4 shrink-0 text-muted-foreground" />
                  <span className="min-w-0 flex-1 truncate">{doc.filename}</span>
                  <button
                    type="button"
                    onClick={() => download(doc)}
                    aria-label={t("generatePdf")}
                    className="inline-grid h-10 w-10 place-items-center rounded-full text-muted-foreground hover:bg-muted hover:text-foreground"
                  >
                    <Download className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <SignaturePanel documentId={quote.id} documentType="quote" documentStatus={quote.status} />
    </div>
  );
}
