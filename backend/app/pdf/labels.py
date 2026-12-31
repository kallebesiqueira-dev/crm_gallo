"""Words, dates and amounts of a generated document, per language.

The wording follows `frontend/messages/*.json`, so the PDF says what the
screen says. Romansh readers get German, like the sample data of the demo.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

_KEYS = (
    "quote", "contract", "deal", "customer", "prepared_by", "issued", "valid_until", "status",
    "description", "quantity", "unit_price", "line_total", "subtotal", "tax", "total", "notes",
    "value", "starts", "ends", "renewal", "every_months", "no", "terms", "stage",
    "expected_close", "signature", "page", "no_lines", "yes",
)  # fmt: skip

_WORDS = {
    "en": (
        "Quote", "Contract", "Deal summary", "Customer", "Prepared by", "Issued", "Valid until",
        "Status", "Description", "Qty", "Unit price", "Total", "Subtotal", "Tax", "Total",
        "Notes", "Contract value", "Effective date", "End date", "Auto-renew", "Every {n} months",
        "No", "Terms", "Stage", "Expected close", "Date and signature", "Page {n} of {total}",
        "No line items yet", "Yes",
    ),
    "pt": (
        "Orçamento", "Contrato", "Resumo do negócio", "Cliente", "Preparado por", "Emitido em",
        "Válido até", "Status", "Descrição", "Qtd", "Preço unit.", "Total", "Subtotal",
        "Imposto", "Total", "Observações", "Valor do contrato", "Data de início",
        "Data de término", "Renovação automática", "A cada {n} meses", "Não", "Termos", "Etapa",
        "Fechamento previsto", "Data e assinatura", "Página {n} de {total}",
        "Nenhum item ainda", "Sim",
    ),
    "it": (
        "Preventivo", "Contratto", "Riepilogo trattativa", "Cliente", "Preparato da",
        "Emesso il", "Valido fino al", "Stato", "Descrizione", "Qtà", "Prezzo unit.", "Totale",
        "Subtotale", "Imposta", "Totale", "Note", "Valore del contratto", "Data di inizio",
        "Data di fine", "Rinnovo automatico", "Ogni {n} mesi", "No", "Termini", "Fase",
        "Chiusura prevista", "Data e firma", "Pagina {n} di {total}", "Nessuna voce", "Sì",
    ),
    "es": (
        "Presupuesto", "Contrato", "Resumen del negocio", "Cliente", "Preparado por", "Emitido",
        "Válido hasta", "Estado", "Descripción", "Cant.", "Precio unit.", "Total", "Subtotal",
        "Impuesto", "Total", "Notas", "Valor del contrato", "Fecha de inicio", "Fecha de fin",
        "Renovación automática", "Cada {n} meses", "No", "Términos", "Etapa", "Cierre previsto",
        "Fecha y firma", "Página {n} de {total}", "Sin líneas todavía", "Sí",
    ),
    "fr": (
        "Devis", "Contrat", "Résumé de l'affaire", "Client", "Préparé par", "Émis le",
        "Valable jusqu'au", "Statut", "Description", "Qté", "Prix unit.", "Total", "Sous-total",
        "Taxe", "Total", "Notes", "Valeur du contrat", "Date d'effet", "Date de fin",
        "Renouvellement automatique", "Tous les {n} mois", "Non", "Conditions", "Étape",
        "Clôture prévue", "Date et signature", "Page {n} sur {total}", "Aucune ligne", "Oui",
    ),
    "de": (
        "Angebot", "Vertrag", "Deal-Übersicht", "Kunde", "Erstellt von", "Ausgestellt am",
        "Gültig bis", "Status", "Beschreibung", "Menge", "Einzelpreis", "Summe",
        "Zwischensumme", "Steuer", "Gesamt", "Notizen", "Vertragswert", "Beginn", "Ende",
        "Automatische Verlängerung", "Alle {n} Monate", "Nein", "Bedingungen", "Phase",
        "Erwarteter Abschluss", "Datum und Unterschrift", "Seite {n} von {total}",
        "Noch keine Positionen", "Ja",
    ),
}  # fmt: skip

_STATE_KEYS = (
    "draft", "sent", "accepted", "declined", "expired", "signed", "active", "terminated",
    "new", "qualified", "proposal_sent", "negotiation", "won", "lost",
)  # fmt: skip

_STATES = {
    "en": (
        "Draft", "Sent", "Accepted", "Declined", "Expired", "Signed", "Active", "Terminated",
        "New", "Qualified", "Proposal sent", "Negotiation", "Won", "Lost",
    ),
    "pt": (
        "Rascunho", "Enviado", "Aceito", "Recusado", "Expirado", "Assinado", "Ativo",
        "Encerrado", "Novo", "Qualificado", "Proposta enviada", "Negociação", "Ganho", "Perdido",
    ),
    "it": (
        "Bozza", "Inviato", "Accettato", "Rifiutato", "Scaduto", "Firmato", "Attivo", "Risolto",
        "Nuovo", "Qualificato", "Proposta inviata", "Negoziazione", "Vinto", "Perso",
    ),
    "es": (
        "Borrador", "Enviado", "Aceptado", "Rechazado", "Caducado", "Firmado", "Activo",
        "Rescindido", "Nuevo", "Cualificado", "Propuesta enviada", "Negociación", "Ganado",
        "Perdido",
    ),
    "fr": (
        "Brouillon", "Envoyé", "Accepté", "Refusé", "Expiré", "Signé", "Actif", "Résilié",
        "Nouveau", "Qualifié", "Proposition envoyée", "Négociation", "Gagné", "Perdu",
    ),
    "de": (
        "Entwurf", "Gesendet", "Angenommen", "Abgelehnt", "Abgelaufen", "Unterzeichnet", "Aktiv",
        "Gekündigt", "Neu", "Qualifiziert", "Angebot gesendet", "Verhandlung", "Gewonnen",
        "Verloren",
    ),
}  # fmt: skip

LABELS = {
    lang: {
        **dict(zip(_KEYS, words, strict=True)),
        "states": dict(zip(_STATE_KEYS, _STATES[lang], strict=True)),
    }
    for lang, words in _WORDS.items()
}

_NBSP = "\u00a0"
# (thousands separator, decimal separator)
_SEPARATORS = {
    "en": (",", "."),
    "pt": (".", ","),
    "it": (".", ","),
    "es": (".", ","),
    "fr": (_NBSP, ","),
    "de": ("’", "."),  # noqa: RUF001 - Swiss grouping, as on the screen
}
_SYMBOLS = {"EUR": "€", "USD": "$", "GBP": "£"}


def language_of(locale: str | None) -> str:
    language = (locale or "en").lower().split("-")[0]
    if language == "rm":
        return "de"
    return language if language in LABELS else "en"


def format_number(value: Any, language: str, *, places: int = 2) -> str:
    thousands, decimal = _SEPARATORS[language]
    text = f"{Decimal(str(value or 0)):,.{places}f}"
    return text.replace(",", "\0").replace(".", decimal).replace("\0", thousands)


def format_quantity(value: Any, language: str) -> str:
    """Up to three decimals, without trailing zeros: 2, 1.5, 0.125."""
    amount = Decimal(str(value or 0)).quantize(Decimal("0.001"))
    places = max(0, -int(amount.normalize().as_tuple().exponent))
    return format_number(amount, language, places=places)


def format_money(value: Any, currency: str, language: str) -> str:
    amount = format_number(value, language)
    symbol = _SYMBOLS.get(currency)
    if language == "en" and symbol:
        return f"{symbol}{amount}"
    if language in ("en", "pt", "de"):
        return f"{symbol or currency}{_NBSP}{amount}"
    return f"{amount}{_NBSP}{symbol or currency}"


def format_date(value: date | None, language: str) -> str | None:
    if value is None:
        return None
    if language == "en":
        return f"{value.day} {value:%b %Y}"
    return f"{value:%d.%m.%Y}" if language == "de" else f"{value:%d/%m/%Y}"
