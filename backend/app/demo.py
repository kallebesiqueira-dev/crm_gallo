"""One-click demo: every visitor gets a private workspace that expires.

A single shared demo account goes stale (its "today" is the day it was
seeded) and whatever one visitor types is what the next one sees. Here
each click builds a small company whose dates are relative to now, and
workspaces older than `DEMO_TTL` are deleted on the way.
"""

from __future__ import annotations

import secrets
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from fastapi import Depends, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import SessionLocal, set_current_org_id
from app.deps import get_current_user, oauth2_scheme
from app.models import (
    DEMO_EMAIL_DOMAIN,
    BillingCycle,
    Company,
    Currency,
    Customer,
    Deal,
    DealStage,
    GoalMetric,
    GoalPeriod,
    Lead,
    LeadStage,
    NextActionType,
    Note,
    Organization,
    OrgMembership,
    Plan,
    Product,
    Quote,
    QuoteLineItem,
    QuoteStatus,
    SalesGoal,
    Task,
    TaskPriority,
    TaskStatus,
    User,
    UserRole,
)
from app.security import hash_password

DEMO_SLUG_PREFIX = "demo-"
DEMO_TTL = timedelta(hours=24)
# Ceiling on live workspaces, so a script cannot fill the database. The
# oldest one makes room for the next visitor.
DEMO_MAX_LIVE = 300

# Deals and products, in the language of the page. English is the key.
_NAMES: dict[str, tuple[str, ...]] = {
    "en": (
        "Flagship Zurich",
        "Window campaign",
        "Menu glassware",
        "Lobby lights",
        "Showroom Milano",
        "Retainer 2027",
        "Summer terrace",
        "Atelier Paris",
        "Pendant lamp",
        "Glass panel",
        "Installation day",
    ),
    "it": (
        "Flagship Zurigo",
        "Campagna vetrine",
        "Calici per il menù",
        "Luci della hall",
        "Showroom Milano",
        "Contratto annuale 2027",
        "Terrazza estiva",
        "Atelier Parigi",
        "Lampada a sospensione",
        "Pannello in vetro",
        "Giornata di montaggio",
    ),
    "pt": (
        "Flagship Zurique",
        "Campanha de vitrine",
        "Taças do cardápio",
        "Luzes do lobby",
        "Showroom Milão",
        "Contrato anual 2027",
        "Terraço de verão",
        "Ateliê Paris",
        "Luminária pendente",
        "Painel de vidro",
        "Dia de instalação",
    ),
    "es": (
        "Flagship Zúrich",
        "Campaña de escaparate",
        "Copas para la carta",
        "Luces del vestíbulo",
        "Showroom Milán",
        "Contrato anual 2027",
        "Terraza de verano",
        "Atelier París",
        "Lámpara colgante",
        "Panel de vidrio",
        "Día de instalación",
    ),
    "fr": (
        "Flagship Zurich",
        "Campagne vitrine",
        "Verres pour la carte",
        "Lumières du hall",
        "Showroom Milan",
        "Contrat annuel 2027",
        "Terrasse d'été",
        "Atelier Paris",
        "Lampe suspendue",
        "Panneau de verre",
        "Journée de pose",
    ),
    "de": (
        "Flagship Zürich",
        "Schaufensterkampagne",
        "Gläser zur Karte",
        "Licht für die Lobby",
        "Showroom Mailand",
        "Jahresvertrag 2027",
        "Sommerterrasse",
        "Atelier Paris",
        "Pendelleuchte",
        "Glaspaneel",
        "Montagetag",
    ),
}

_TASKS: dict[str, tuple[str, ...]] = {
    "en": (
        "Call Elena about the flagship delivery",
        "Send the revised quote to Porto & Co",
        "Prepare the Zurich site visit",
        "Ask Sofia for the store opening hours",
        "Book the sample shipment",
        "Thank Jonas for the referral",
    ),
    "it": (
        "Chiamare Elena per la consegna del flagship",
        "Inviare il preventivo rivisto a Porto & Co",
        "Preparare il sopralluogo a Zurigo",
        "Chiedere a Sofia gli orari di apertura",
        "Prenotare la spedizione dei campioni",
        "Ringraziare Jonas per il contatto",
    ),
    "pt": (
        "Ligar para Elena sobre a entrega da flagship",
        "Enviar o orçamento revisado à Porto & Co",
        "Preparar a visita técnica em Zurique",
        "Pedir à Sofia o horário de abertura da loja",
        "Agendar o envio das amostras",
        "Agradecer ao Jonas pela indicação",
    ),
    "es": (
        "Llamar a Elena por la entrega del flagship",
        "Enviar el presupuesto revisado a Porto & Co",
        "Preparar la visita técnica en Zúrich",
        "Pedir a Sofia el horario de apertura",
        "Reservar el envío de las muestras",
        "Agradecer a Jonas la recomendación",
    ),
    "fr": (
        "Appeler Elena pour la livraison du flagship",
        "Envoyer le devis révisé à Porto & Co",
        "Préparer la visite du site à Zurich",
        "Demander à Sofia les horaires du magasin",
        "Réserver l'envoi des échantillons",
        "Remercier Jonas pour la recommandation",
    ),
    "de": (
        "Elena wegen der Flagship-Lieferung anrufen",
        "Überarbeitete Offerte an Porto & Co senden",
        "Ortstermin in Zürich vorbereiten",
        "Sofia nach den Öffnungszeiten fragen",
        "Musterversand buchen",
        "Jonas für die Empfehlung danken",
    ),
}


def demo_open() -> bool:
    """On for deploys backed by the Neon demo database, or when asked for."""
    settings = get_settings()
    return settings.demo_enabled or bool(settings.neon_database_url)


async def block_demo_writes(
    request: Request,
    bearer: str | None = Depends(oauth2_scheme),
) -> None:
    """Keep anonymous visitors away from anything that leaves the app:
    invitations, webhooks, messages, uploads, payments and API keys.

    Reads through a session of its own: the request's transaction must begin
    after its route has named the tenant, or row-level security hides the row
    (public signing links resolve their tenant from the token)."""
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    try:
        async with SessionLocal() as db:
            user = await get_current_user(request, bearer, db)
    except HTTPException:
        return  # not signed in: the route's own auth decides
    if user.is_demo:
        raise HTTPException(status_code=403, detail="demo_not_available")


async def purge_old(db: AsyncSession) -> None:
    """Drop expired workspaces, then the oldest ones above the ceiling."""
    # The slug alone is not proof: a customer may well be called "Demo Ltd".
    demos = (
        select(Organization.id)
        .join(OrgMembership, OrgMembership.organization_id == Organization.id)
        .join(User, User.id == OrgMembership.user_id)
        .where(
            Organization.slug.startswith(DEMO_SLUG_PREFIX),
            User.email.endswith(f"@{DEMO_EMAIL_DOMAIN}"),
        )
    )
    newest_first = demos.order_by(Organization.created_at.desc())
    old = (
        await db.scalars(
            demos.where(Organization.created_at < datetime.now(UTC) - DEMO_TTL).union(
                newest_first.offset(DEMO_MAX_LIVE - 1)
            )
        )
    ).all()
    if old:
        await db.execute(
            delete(User).where(
                User.last_active_org_id.in_(old), User.email.endswith(f"@{DEMO_EMAIL_DOMAIN}")
            )
        )
        await db.execute(delete(Organization).where(Organization.id.in_(old)))
        await db.commit()


async def create_workspace(db: AsyncSession, locale: str) -> User:
    """Build a workspace and return its owner. Commits."""
    key = secrets.token_hex(8)
    now = datetime.now(UTC)
    org = Organization(
        name="Atelier Nord",
        slug=f"{DEMO_SLUG_PREFIX}{key}",
        plan=Plan.premium,
        billing_cycle=BillingCycle.yearly,
        default_currency=Currency.EUR,
        plan_started_at=now,
    )
    db.add(org)
    await db.flush()
    user = User(
        email=f"{key}@{DEMO_EMAIL_DOMAIN}",
        full_name="Mara Keller",
        # A password nobody has seen, so the only way in is the session.
        hashed_password=hash_password(secrets.token_urlsafe(32)),
        role=UserRole.admin,
        locale=locale,
        display_currency=Currency.EUR,
        is_active=True,
        email_verified=True,
        last_active_org_id=org.id,
    )
    db.add(user)
    await db.flush()
    db.add(OrgMembership(user_id=user.id, organization_id=org.id, role=UserRole.admin))
    await db.commit()
    # The RLS setting is applied when a transaction begins, so the rows
    # below need a fresh one that already knows the tenant.
    set_current_org_id(org.id)
    await fill_workspace(db, org, user, locale)
    await db.commit()
    return user


async def fill_workspace(db: AsyncSession, org: Organization, user: User, locale: str) -> None:
    now = datetime.now(UTC)
    today = now.date()
    own = {"organization_id": org.id, "owner_id": user.id}
    # No Romansh sample data: German is the closest one its readers share.
    language = "de" if locale == "rm" else locale
    names = dict(zip(_NAMES["en"], _NAMES.get(language, _NAMES["en"]), strict=True))

    companies = [
        Company(
            **own,
            name=name,
            industry=industry,
            country=country,
            size=size,
            website=f"https://{host}.example",
            email=f"hello@{host}.example",
        )
        for name, industry, country, size, host in (
            ("Helvetia Glass", "Manufacturing", "CH", 120, "helvetia-glass"),
            ("Lumen Studio", "Design", "IT", 18, "lumen"),
            ("Porto & Co", "Hospitality", "PT", 40, "portoandco"),
            ("Brava Retail", "Retail", "ES", 75, "brava"),
        )
    ]
    db.add_all(companies)
    await db.flush()

    customers = [
        Customer(
            **own,
            first_name=first,
            last_name=last,
            email=f"{first}.{last}@{host}.example".lower(),
            company=companies[c].name,
            company_id=companies[c].id,
            country=country,
        )
        for first, last, host, c, country in (
            ("Elena", "Vogel", "helvetia-glass", 0, "CH"),
            ("Luca", "Bianchi", "lumen", 1, "IT"),
            ("Ines", "Costa", "portoandco", 2, "PT"),
            ("Sofia", "Navarro", "brava", 3, "ES"),
            ("Jonas", "Meier", "helvetia-glass", 0, "CH"),
            ("Chloe", "Martin", "lumen", 1, "FR"),
        )
    ]
    db.add_all(customers)
    await db.flush()  # the deals below need their ids

    stage = LeadStage
    db.add_all(
        Lead(
            **own,
            first_name=first,
            last_name=last,
            email=f"{first}@{company.split()[0]}.example".lower(),
            company=company,
            country=country,
            stage=lead_stage,
            source=source,
            budget=Decimal(budget),
            ai_score=score,
            ai_priority="high" if score >= 75 else "medium" if score >= 50 else "low",
            ai_conversion_probability=score / 100,
            created_at=now - timedelta(days=age),
        )
        for first, last, company, country, lead_stage, source, budget, score, age in (
            ("Nora", "Keller", "Feld Logistics", "DE", stage.new, "website", 14000, 58, 0),
            ("Hugo", "Pereira", "Ribeira Foods", "PT", stage.contacted, "referral", 22000, 71, 1),
            ("Amina", "Diallo", "Sahel Solar", "FR", stage.qualified, "event", 60000, 86, 2),
            (
                "Theo",
                "Brunner",
                "Alpen Mobility",
                "CH",
                stage.proposal_sent,
                "website",
                41000,
                79,
                4,
            ),
            ("Marta", "Rossi", "Forno Rossi", "IT", stage.new, "whatsapp", 9000, 44, 1),
            ("Ivan", "Horvat", "Adria Marine", "HR", stage.negotiation, "referral", 75000, 91, 9),
            ("Lea", "Dubois", "Maison Lea", "FR", stage.won, "website", 18000, 88, 30),
            ("Pablo", "Ruiz", "Ruiz Hermanos", "ES", stage.won, "event", 26000, 82, 45),
            ("Greta", "Lind", "Nordic Tiles", "SE", stage.won, "referral", 31000, 84, 60),
            ("Omar", "Haddad", "Cedar Trade", "FR", stage.lost, "website", 12000, 35, 50),
        )
    )

    # title, value, stage, customer, close in days, action, hours until the action
    d, a = DealStage, NextActionType
    open_deals = [
        Deal(
            **own,
            title=names[title],
            value=Decimal(value),
            currency=Currency.EUR,
            stage=deal_stage,
            probability=probability,
            expected_close_date=today + timedelta(days=close_in),
            customer_id=customers[c].id,
            company_id=customers[c].company_id,
            sort_index=index,
            next_action_type=action,
            next_action_at=_working_time(now, hours) if action else None,
        )
        for index, (title, value, deal_stage, probability, c, close_in, action, hours) in enumerate(
            (
                ("Flagship Zurich", 92000, d.negotiation, 75, 0, 2, a.call, 0),
                ("Window campaign", 27500, d.negotiation, 65, 3, 4, a.chase, -26),
                ("Menu glassware", 18600, d.proposal_sent, 50, 2, 6, a.proposal, 0),
                ("Lobby lights", 54000, d.proposal_sent, 45, 4, 12, a.meeting, 24),
                ("Showroom Milano", 48000, d.qualified, 30, 1, 18, a.meeting, 48),
                ("Retainer 2027", 36000, d.qualified, 30, 0, 25, a.follow_up, 72),
                ("Summer terrace", 12400, d.new, 10, 3, 32, a.email, 24),
                ("Atelier Paris", 21800, d.new, 10, 5, 40, None, 0),
            )
        )
    ]
    db.add_all(open_deals)

    # A year of closed deals gives the revenue chart a shape.
    history = (14, 19, 16, 24, 21, 30, 27, 35, 29, 41, 38, 52)
    month = today.replace(day=1)
    for back, thousands in enumerate(reversed(history)):
        closed = datetime.combine(_months_before(month, back), time(10), UTC)
        db.add(
            Deal(
                **own,
                title=f"{companies[back % 4].name} {closed:%m/%y}",
                value=Decimal(thousands * 1000),
                currency=Currency.EUR,
                stage=d.won,
                probability=100,
                expected_close_date=closed.date(),
                customer_id=customers[back % 4].id,
                company_id=companies[back % 4].id,
                sort_index=20 + back,
                created_at=closed - timedelta(days=20),
                updated_at=min(closed, now),
            )
        )

    products = [
        Product(**own, name=names[name], price=Decimal(price))
        for name, price in (("Pendant lamp", 420), ("Glass panel", 1150), ("Installation day", 780))
    ]
    db.add_all(products)

    q = QuoteStatus
    for n, (title, c, status, valid_in, lines) in enumerate(
        (
            ("Flagship Zurich", 0, q.accepted, 10, ((0, 80), (1, 40), (2, 12))),
            ("Menu glassware", 2, q.sent, 9, ((1, 14), (2, 3))),
            ("Lobby lights", 4, q.sent, -2, ((0, 90), (2, 20))),
            ("Showroom Milano", 1, q.draft, 21, ((0, 60), (1, 20))),
        ),
        1,
    ):
        prices = (420, 1150, 780)
        subtotal = sum(Decimal(prices[p]) * qty for p, qty in lines)
        quote = Quote(
            **own,
            number=f"Q-{today.year}-{n:04d}",
            title=names[title],
            status=status,
            currency=Currency.EUR,
            customer_id=customers[c].id,
            valid_until=today + timedelta(days=valid_in),
            subtotal=subtotal,
            total=subtotal,
            sent_at=None if status == q.draft else now - timedelta(days=5),
            accepted_at=now - timedelta(days=1) if status == q.accepted else None,
        )
        db.add(quote)
        await db.flush()
        db.add_all(
            QuoteLineItem(
                organization_id=org.id,
                quote_id=quote.id,
                description=products[p].name,
                quantity=Decimal(qty),
                unit_price=Decimal(prices[p]),
                line_total=Decimal(prices[p]) * qty,
                sort_index=i,
            )
            for i, (p, qty) in enumerate(lines)
        )
    await db.flush()

    titles = _TASKS.get(language, _TASKS["en"])
    t, p = TaskStatus, TaskPriority
    db.add_all(
        Task(
            organization_id=org.id,
            title=title,
            status=status,
            priority=priority,
            due_date=today + timedelta(days=due),
            assignee_id=user.id,
            customer_id=customers[c].id,
        )
        for title, (status, priority, due, c) in zip(
            titles,
            (
                (t.todo, p.high, 0, 0),
                (t.in_progress, p.high, 0, 2),
                (t.todo, p.medium, 2, 4),
                (t.todo, p.low, 3, 3),
                (t.todo, p.medium, -1, 1),
                (t.done, p.low, -2, 4),
            ),
            strict=True,
        )
    )
    db.add(
        Note(
            organization_id=org.id,
            author_user_id=user.id,
            entity_type="deal",
            entity_id=open_deals[0].id,
            body=f"80 × {products[0].name}, 40 × {products[1].name}. Bahnhofstrasse 21.",
        )
    )
    db.add(
        SalesGoal(
            organization_id=org.id,
            owner_id=None,
            period=GoalPeriod.month,
            period_start=month,
            metric=GoalMetric.revenue,
            target=Decimal(60000),
        )
    )


def _working_time(now: datetime, hours: int) -> datetime:
    """The end of today for "now", so the action is still ahead of the visitor."""
    if hours == 0:
        return datetime.combine(now.date(), time(23, 30), UTC)
    return now + timedelta(hours=hours)


def _months_before(first: date, months: int) -> date:
    index = first.year * 12 + first.month - 1 - months
    return date(index // 12, index % 12 + 1, 1)
