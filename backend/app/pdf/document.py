"""Quote, contract and deal PDFs drawn in-process with ReportLab.

The worker renders HTML through WeasyPrint, which needs Pango from the
system. A serverless host has neither, so `GET /api/{entity}/{id}/pdf`
draws the document here: pure Python, a few dozen milliseconds, nothing
stored. Tenant text always goes through `_text`, because a ReportLab
paragraph reads `<b>`-style markup.
"""

from __future__ import annotations

import unicodedata
from datetime import UTC, datetime
from functools import lru_cache
from html import escape
from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
)

from app.pdf.labels import (
    LABELS,
    format_date,
    format_money,
    format_quantity,
    language_of,
)

_HERE = Path(__file__).parent

CREAM = HexColor("#fbf5ec")
INK = HexColor("#170d1f")
CORAL = HexColor("#ff5b3a")
SUN = HexColor("#ffb23e")
DUSK = HexColor("#6a3df0")
MUTED = HexColor("#6b6072")
LINE = HexColor("#eadfd0")

DISPLAY, BODY, STRONG = "FunnelDisplay-Bold", "InstrumentSans-Regular", "InstrumentSans-SemiBold"

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 18 * mm
# About ten pages: beyond that the drawing time grows with no reader left.
_PROSE_CHARS = 30_000
WIDTH = PAGE_WIDTH - 2 * MARGIN
HEADER = 30 * mm
FOOTER = 20 * mm

# Letters without a canonical decomposition that the embedded fonts lack.
_LOOKALIKES = str.maketrans("łŁđĐıħĦ", "lLdDihH")


@lru_cache
def _glyphs() -> frozenset[int]:
    """Register the fonts once and return the characters all of them have."""
    faces = []
    for name in (DISPLAY, BODY, STRONG):
        font = TTFont(name, str(_HERE / "fonts" / f"{name}.ttf"))
        pdfmetrics.registerFont(font)
        faces.append(set(font.face.charToGlyph))
    return frozenset(set.intersection(*faces))


def _plain(value: Any) -> str:
    """Text the fonts can draw: `ş` becomes `s`, an emoji disappears and a
    letter of another script becomes `?` instead of an empty box."""
    known = _glyphs()
    out = []
    for char in unicodedata.normalize("NFC", str(value or "")).replace("\t", " "):
        if char == "\n" or ord(char) in known:
            out.append(char)
            continue
        base = [
            c for c in unicodedata.normalize("NFKD", char).translate(_LOOKALIKES) if ord(c) in known
        ]
        out.extend(base or ("?" if char.isalpha() else ""))
    return "".join(out)


def _text(value: Any) -> str:
    """One paragraph. Line breaks become spaces: a table row full of them
    grows taller than the page and cannot be laid out."""
    return escape(" ".join(_plain(value).split()))


def _fit(value: Any, font: str, size: float, width: float) -> str:
    """Cut a one-line text so that it ends with an ellipsis inside `width`."""
    text = " ".join(_plain(value).split())
    if pdfmetrics.stringWidth(text, font, size) <= width:
        return text
    while text and pdfmetrics.stringWidth(f"{text}…", font, size) > width:
        text = text[:-1]
    return f"{text.rstrip()}…"


def _style(font: str, size: float, color: Any = INK, **extra: Any) -> ParagraphStyle:
    extra.setdefault("leading", size * 1.4)
    return ParagraphStyle(font, fontName=font, fontSize=size, textColor=color, **extra)


_TITLE = _style(DISPLAY, 25, leading=29)
_HEADING = _style(DISPLAY, 13, leading=17, spaceBefore=16, spaceAfter=5)
_LABEL = _style(STRONG, 7.5, MUTED)
_VALUE = _style(STRONG, 10)
_CELL = _style(BODY, 9.5)
_CELL_RIGHT = _style(BODY, 9.5, alignment=TA_RIGHT)
_CELL_STRONG = _style(STRONG, 9.5, alignment=TA_RIGHT)
_PROSE = _style(BODY, 10, leading=15.5, spaceAfter=5)


class _Pill(Flowable):
    """The status, as a rounded tag."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.text = _plain(text)
        self.width = pdfmetrics.stringWidth(self.text, STRONG, 8.5) + 18
        self.height = 17

    def draw(self) -> None:
        self.canv.setFillColor(SUN)
        self.canv.roundRect(0, 0, self.width, self.height, self.height / 2, stroke=0, fill=1)
        self.canv.setFillColor(INK)
        self.canv.setFont(STRONG, 8.5)
        self.canv.drawCentredString(self.width / 2, 5.4, self.text)


class _Amount(Flowable):
    """The one figure the reader looks for, on an ink card."""

    def __init__(self, label: str, amount: str, width: float) -> None:
        super().__init__()
        self.label, self.amount = _plain(label), _plain(amount)
        self.width, self.height = width, 17 * mm

    def draw(self) -> None:
        c = self.canv
        c.setFillColor(INK)
        c.roundRect(0, 0, self.width, self.height, 10, stroke=0, fill=1)
        c.setFillColor(CREAM)
        c.setFont(STRONG, 9.5)
        c.drawString(16, self.height / 2 - 3, self.label)
        room = self.width - 44 - pdfmetrics.stringWidth(self.label, STRONG, 9.5)
        size = 23.0
        while size > 10 and pdfmetrics.stringWidth(self.amount, DISPLAY, size) > room:
            size -= 1
        c.setFillColor(SUN)
        c.setFont(DISPLAY, size)
        c.drawRightString(self.width - 16, self.height / 2 - size * 0.35, self.amount)


class _SignatureLine(Flowable):
    def __init__(self, name: str, hint: str, width: float) -> None:
        super().__init__()
        self.name, self.hint = name, hint
        self.width, self.height = width, 27 * mm

    def draw(self) -> None:
        c = self.canv
        c.setStrokeColor(INK)
        c.setLineWidth(0.8)
        c.line(0, 28, self.width, 28)
        c.setFillColor(INK)
        c.setFont(STRONG, 9.5)
        c.drawString(0, 15, _fit(self.name, STRONG, 9.5, self.width))
        c.setFillColor(MUTED)
        c.setFont(BODY, 8)
        c.drawString(0, 4, self.hint)


class _CountingCanvas(Canvas):
    """Holds every page back until the total is known, for "Page 1 of 3"."""

    page_label = ""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._pages: list[dict[str, Any]] = []

    def showPage(self) -> None:
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        for number, page in enumerate(self._pages, start=1):
            self.__dict__.update(page)
            self.setFillColor(MUTED)
            self.setFont(BODY, 8)
            self.drawRightString(
                PAGE_WIDTH - MARGIN,
                FOOTER / 2 - 3,
                self.page_label.format(n=number, total=len(self._pages)),
            )
            super().showPage()
        super().save()


def _facts(pairs: list[tuple[str, str | None]]) -> Table:
    """Label over value, four in a row."""
    cells = [
        [Paragraph(_text(label), _LABEL), Paragraph(_text(value), _VALUE)]
        for label, value in pairs
        if value
    ]
    rows = [cells[i : i + 4] for i in range(0, len(cells), 4)]
    rows = [row + [""] * (4 - len(row)) for row in rows]
    return Table(
        rows,
        colWidths=[WIDTH / 4] * 4,
        style=[
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("LINEABOVE", (0, 0), (-1, -1), 0.6, LINE),
        ],
    )


def _prose(heading: str, text: str | None) -> list[Flowable]:
    lines = [line for line in (text or "")[:_PROSE_CHARS].splitlines() if line.strip()]
    if not lines:
        return []
    paragraphs = [Paragraph(_text(line), _PROSE) for line in lines]
    return [KeepTogether([Paragraph(_text(heading), _HEADING), paragraphs[0]]), *paragraphs[1:]]


def _line_items(ctx: dict[str, Any], words: dict[str, Any], language: str) -> Table:
    head_left = _style(STRONG, 8, CREAM)
    head_right = _style(STRONG, 8, CREAM, alignment=TA_RIGHT)
    rows: list[list[Any]] = [
        [
            Paragraph(_text(words["description"]), head_left),
            Paragraph(_text(words["quantity"]), head_right),
            Paragraph(_text(words["unit_price"]), head_right),
            Paragraph(_text(words["line_total"]), head_right),
        ]
    ]
    for item in ctx["line_items"]:
        rows.append(
            [
                Paragraph(_text(item["description"]), _CELL),
                Paragraph(format_quantity(item["quantity"], language), _CELL_RIGHT),
                Paragraph(format_money(item["unit_price"], ctx["currency"], language), _CELL_RIGHT),
                Paragraph(
                    format_money(item["line_total"], ctx["currency"], language), _CELL_STRONG
                ),
            ]
        )
    if not ctx["line_items"]:
        rows.append([Paragraph(_text(words["no_lines"]), _CELL), "", "", ""])
    return Table(
        rows,
        colWidths=[WIDTH - 90 * mm, 20 * mm, 35 * mm, 35 * mm],
        repeatRows=1,
        cornerRadii=[8, 8, 8, 8],
        style=[
            ("BACKGROUND", (0, 0), (-1, 0), INK),
            ("BACKGROUND", (0, 1), (-1, -1), white),
            ("LINEBELOW", (0, 1), (-1, -2), 0.6, LINE),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ],
    )


def _totals(ctx: dict[str, Any], words: dict[str, Any], language: str) -> Table:
    width = 82 * mm
    currency = ctx["currency"]
    tax = f"{words['tax']} ({format_quantity(ctx['tax_rate'], language)}%)"
    sums = Table(
        [
            [
                Paragraph(_text(words["subtotal"]), _CELL),
                Paragraph(format_money(ctx["subtotal"], currency, language), _CELL_RIGHT),
            ],
            [
                Paragraph(_text(tax), _CELL),
                Paragraph(format_money(ctx["tax_amount"], currency, language), _CELL_RIGHT),
            ],
        ],
        colWidths=[width / 2] * 2,
        style=[("LEFTPADDING", (0, 0), (-1, -1), 16), ("RIGHTPADDING", (0, 0), (-1, -1), 16)],
    )
    total = _Amount(words["total"], format_money(ctx["total"], currency, language), width)
    return Table(
        [["", [sums, Spacer(0, 5), total]]],
        colWidths=[WIDTH - width, width],
        style=[("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)],
    )


def _quote(ctx: dict[str, Any], words: dict[str, Any], language: str) -> list[Flowable]:
    return [
        _facts(
            [
                (words["customer"], ctx["customer_name"]),
                (words["prepared_by"], ctx["owner_name"]),
                (words["issued"], format_date(ctx["created_at"], language)),
                (words["valid_until"], format_date(ctx["valid_until"], language)),
            ]
        ),
        Spacer(0, 12),
        _line_items(ctx, words, language),
        Spacer(0, 10),
        _totals(ctx, words, language),
        *_prose(words["notes"], ctx["notes"]),
    ]


def _contract(ctx: dict[str, Any], words: dict[str, Any], language: str) -> list[Flowable]:
    """The contract's `notes` are internal (the form says so): not printed."""
    renewal = words["yes"] if ctx["auto_renew"] else words["no"]
    if ctx["auto_renew"] and ctx["renewal_term_months"]:
        renewal = words["every_months"].format(n=ctx["renewal_term_months"])
    column = (WIDTH - 12 * mm) / 2
    signatures = Table(
        [
            [
                _SignatureLine(name, words["signature"], column)
                for name in (ctx["org_name"], ctx["customer_name"] or words["customer"])
            ]
        ],
        colWidths=[WIDTH / 2] * 2,
        style=[("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)],
    )
    return [
        _Amount(words["value"], format_money(ctx["value"], ctx["currency"], language), WIDTH),
        Spacer(0, 12),
        _facts(
            [
                (words["customer"], ctx["customer_name"]),
                (words["prepared_by"], ctx["owner_name"]),
                (words["issued"], format_date(ctx["created_at"], language)),
                (words["starts"], format_date(ctx["effective_date"], language)),
                (words["ends"], format_date(ctx["end_date"], language)),
                (words["renewal"], renewal),
            ]
        ),
        *_prose(words["terms"], ctx["body"]),
        Spacer(0, 14),
        signatures,
    ]


def _deal(ctx: dict[str, Any], words: dict[str, Any], language: str) -> list[Flowable]:
    return [
        _Amount(words["total"], format_money(ctx["value"], ctx["currency"], language), WIDTH),
        Spacer(0, 12),
        _facts(
            [
                (words["customer"], ctx["customer_name"]),
                (words["prepared_by"], ctx["owner_name"]),
                (words["issued"], format_date(datetime.now(UTC).date(), language)),
                (words["expected_close"], format_date(ctx["expected_close_date"], language)),
            ]
        ),
        *_prose(words["notes"], ctx["description"]),
    ]


_BODIES = {"quote": _quote, "contract": _contract, "deal": _deal}


def _draw_page(org_name: str, reference: str):
    def draw(c: Canvas, _: BaseDocTemplate) -> None:
        c.setFillColor(CREAM)
        c.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, stroke=0, fill=1)

        bottom = PAGE_HEIGHT - HEADER
        c.setFillColor(INK)
        c.rect(0, bottom, PAGE_WIDTH, HEADER, stroke=0, fill=1)
        for index, color in enumerate((CORAL, SUN, DUSK)):
            c.setFillColor(color)
            c.rect(index * PAGE_WIDTH / 3, bottom - 4, PAGE_WIDTH / 3 + 1, 4, stroke=0, fill=1)

        baseline = bottom + HEADER / 2 - 6
        c.setFillColor(SUN)
        c.setFont(STRONG, 10)
        c.drawRightString(PAGE_WIDTH - MARGIN, baseline + 1, reference)
        room = WIDTH - pdfmetrics.stringWidth(reference, STRONG, 10) - 20
        c.setFillColor(CREAM)
        c.setFont(DISPLAY, 19)
        c.drawString(MARGIN, baseline, _fit(org_name, DISPLAY, 19, room))

        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.line(MARGIN, FOOTER - 6, PAGE_WIDTH - MARGIN, FOOTER - 6)
        c.saveState()
        badge = c.beginPath()
        badge.roundRect(MARGIN, FOOTER / 2 - 9, 18, 18, 4)
        c.clipPath(badge, stroke=0)
        c.drawImage(str(_HERE / "mark.png"), MARGIN, FOOTER / 2 - 9, 18, 18)
        c.restoreState()
        c.setFillColor(INK)
        c.setFont(STRONG, 8.5)
        c.drawString(MARGIN + 24, FOOTER / 2 - 3, "Gallo CRM")

    return draw


def render_document(kind: str, ctx: dict[str, Any], locale: str | None) -> bytes:
    """Draw a `quote`, `contract` or `deal` from its `app.pdf.context` dict."""
    _glyphs()
    language = language_of(locale)
    words = LABELS[language]
    title = ctx["deal_title"] if kind == "deal" else ctx["title"]
    reference = words[kind]
    if kind != "deal":
        reference += f" {ctx['number']}"
        if ctx["version"] > 1:
            reference += f" · v{ctx['version']}"

    out = BytesIO()
    doc = BaseDocTemplate(
        out,
        pagesize=A4,
        title=_plain(f"{reference} - {title}"),
        author=_plain(ctx["org_name"]),
        creator="Gallo CRM",
        lang=language,
    )
    frame = Frame(
        MARGIN,
        FOOTER,
        WIDTH,
        PAGE_HEIGHT - HEADER - FOOTER - 4 - 9 * mm,
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )
    draw = _draw_page(ctx["org_name"], _fit(reference, STRONG, 10, WIDTH * 0.6))
    doc.addPageTemplates(PageTemplate(frames=[frame], onPage=draw))

    status = _Pill(words["states"][ctx["stage" if kind == "deal" else "status"]])
    story = [
        status,
        Spacer(0, 8),
        Paragraph(_text(title), _TITLE),
        Spacer(0, 14),
        *_BODIES[kind](ctx, words, language),
    ]
    canvas = type("Canvas", (_CountingCanvas,), {"page_label": words["page"]})
    doc.build(story, canvasmaker=canvas)
    return out.getvalue()
