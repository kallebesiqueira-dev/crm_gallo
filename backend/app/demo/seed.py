"""What a visitor finds in a new workspace: one small company at work.

Everything is built in memory first, with its ids, and then written with one
INSERT per table: the hosted database is a network hop away.
"""

from __future__ import annotations

import json
import secrets
import uuid
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from itertools import groupby, pairwise

from sqlalchemy.ext.asyncio import AsyncSession

from app.activities import ActivityType
from app.database import Base
from app.demo.texts import Texts
from app.documents import render_merge
from app.models import (
    DEMO_EMAIL_DOMAIN,
    Activity,
    AuditLog,
    AutomationAction,
    AutomationRule,
    AutomationRun,
    AutomationTrigger,
    Company,
    Contract,
    ContractStatus,
    Conversation,
    Currency,
    Customer,
    Deal,
    DealStage,
    DocumentTemplate,
    EntityTag,
    GoalMetric,
    GoalPeriod,
    ImportEntityType,
    ImportJob,
    ImportStatus,
    Lead,
    LeadStage,
    Message,
    MessageDirection,
    MessageStatus,
    NextActionType,
    Note,
    Notification,
    Organization,
    OrgMembership,
    Product,
    ProductType,
    Quote,
    QuoteLineItem,
    QuoteStatus,
    SalesGoal,
    SavedSegment,
    SignatureRequest,
    SignatureStatus,
    Tag,
    Task,
    TaskPriority,
    TaskStatus,
    Team,
    User,
    UserRole,
    WebForm,
    WhatsAppAccount,
)
from app.notifications import NotificationType
from app.pdf.labels import format_date, format_money, language_of

# Numbers the British and French regulators keep for films and examples, so
# nobody owns them.
ACCOUNT_PHONE = "+44 7700 900100"
_PHONES = ("+44 7700 900111", "+33 6 39 98 00 21", "+44 7700 900133", "+33 6 39 98 00 45")
_NEW_CONTACT_PHONE = "+33 6 39 98 00 58"

IN, OUT = MessageDirection.inbound, MessageDirection.outbound
# Who writes each line of `Texts.chats`, and how many minutes ago. The fourth
# thread is past WhatsApp's 24 hours: only a template can reopen it.
_THREADS = (
    ((IN, 96), (OUT, 90), (IN, 21), (IN, 20)),
    ((IN, 190), (OUT, 182), (IN, 47)),
    ((IN, 460), (OUT, 431), (IN, 415), (OUT, 412)),
    ((IN, 3010), (OUT, 2950)),
    ((IN, 9),),
)


def dead_form_token() -> str:
    """A form token the public endpoint never accepts: it does not start with
    `web_forms.TOKEN_PREFIX`, so a demo form cannot collect from the web."""
    return f"demo_{secrets.token_urlsafe(24)}"


async def fill_workspace(db: AsyncSession, org: Organization, user: User, texts: Texts) -> None:
    """Add the sample rows. The caller has set the tenant, and commits."""
    sample = _Sample(org, user, texts)
    sample.build()
    order = {table.name: i for i, table in enumerate(Base.metadata.sorted_tables)}
    rows = sorted(sample.rows, key=lambda row: order[row.__tablename__])
    for _, group in groupby(rows, key=lambda row: row.__tablename__):
        db.add_all(group)
        await db.flush()
    user.team_id = sample.teams[0].id


class _Sample:
    def __init__(self, org: Organization, user: User, texts: Texts) -> None:
        self.org, self.user, self.texts = org, user, texts
        self.language = language_of(user.locale)
        self.now = datetime.now(UTC)
        self.today = self.now.date()
        self.month = self.today.replace(day=1)
        self.rows: list[Base] = []

    def add[Row: Base](self, model: type[Row], **values) -> Row:
        row = model(id=uuid.uuid4(), organization_id=self.org.id, **values)
        self.rows.append(row)
        return row

    def ago(self, **delta: float) -> datetime:
        return self.now - timedelta(**delta)

    def build(self) -> None:
        self.people()
        self.accounts()
        self.leads()
        self.deals()
        self.quotes()
        self.contracts()
        self.tasks()
        self.goals()
        self.labels()
        self.timeline()
        self.inbox()
        self.forms()
        self.automations()
        self.notifications()
        self.history()

    # ---------- who ----------

    def people(self) -> None:
        self.teams = [
            self.add(Team, name=name, slug=slug)
            for name, slug in zip(self.texts.teams, ("sales", "projects"), strict=True)
        ]
        key = self.user.email.split("@")[0]
        self.colleagues = []
        for first, name, role, team in (
            ("davide", "Davide Conti", UserRole.manager, self.teams[0]),
            ("amelie", "Amélie Roux", UserRole.sales_agent, self.teams[1]),
        ):
            colleague = User(
                id=uuid.uuid4(),
                email=f"{first}.{key}@{DEMO_EMAIL_DOMAIN}",
                full_name=name,
                # The owner's hash: a random password nobody has seen.
                hashed_password=self.user.hashed_password,
                role=role,
                locale=self.user.locale,
                email_verified=True,
                last_active_org_id=self.org.id,
                team_id=team.id,
            )
            membership = OrgMembership(user_id=colleague.id, organization_id=self.org.id, role=role)
            self.rows += [colleague, membership]
            self.colleagues.append(colleague)
        self.davide, self.amelie = self.colleagues

    def accounts(self) -> None:
        own = {"owner_id": self.user.id}
        self.companies = [
            self.add(
                Company,
                **own,
                name=name,
                industry=industry,
                country=country,
                size=size,
                website=f"https://{host}.example",
                email=f"hello@{host}.example",
            )
            for name, industry, country, size, host in (
                ("Helvetia Glass", self.texts.industries[0], "CH", 120, "helvetia-glass"),
                ("Lumen Studio", self.texts.industries[1], "IT", 18, "lumen"),
                ("Porto & Co", self.texts.industries[2], "PT", 40, "portoandco"),
                ("Brava Retail", self.texts.industries[3], "ES", 75, "brava"),
            )
        ]
        self.customers = [
            self.add(
                Customer,
                **own,
                first_name=first,
                last_name=last,
                email=f"{first}.{last}@{host}.example".lower(),
                phone=phone,
                company=self.companies[c].name,
                company_id=self.companies[c].id,
                country=country,
            )
            for first, last, host, c, country, phone in (
                ("Elena", "Vogel", "helvetia-glass", 0, "CH", _PHONES[0]),
                ("Luca", "Bianchi", "lumen", 1, "IT", "+44 7700 900152"),
                ("Ines", "Costa", "portoandco", 2, "PT", _PHONES[3]),
                ("Sofia", "Navarro", "brava", 3, "ES", _PHONES[2]),
                ("Jonas", "Meier", "helvetia-glass", 0, "CH", "+44 7700 900164"),
                ("Chloe", "Martin", "lumen", 1, "FR", "+33 6 39 98 00 72"),
            )
        ]

    def leads(self) -> None:
        s, sent = LeadStage, LeadStage.proposal_sent
        site, referral, fair = self.texts.sources
        self.lead_rows = [
            self.add(
                Lead,
                owner_id=self.user.id,
                first_name=first,
                last_name=last,
                email=f"{first}@{company.split()[0]}.example".lower(),
                company=company,
                country=country,
                stage=stage,
                source=source,
                budget=Decimal(budget),
                ai_score=score,
                ai_priority="high" if score >= 75 else "medium" if score >= 50 else "low",
                ai_conversion_probability=score / 100,
                created_at=self.ago(days=age),
            )
            for first, last, company, country, stage, source, budget, score, age in (
                ("Nora", "Keller", "Feld Logistics", "DE", s.new, site, 14000, 58, 0),
                ("Hugo", "Pereira", "Ribeira Foods", "PT", s.contacted, referral, 22000, 71, 1),
                ("Amina", "Diallo", "Sahel Solar", "FR", s.qualified, fair, 60000, 86, 2),
                ("Theo", "Brunner", "Alpen Mobility", "CH", sent, site, 41000, 79, 4),
                ("Marta", "Rossi", "Forno Rossi", "IT", s.new, "whatsapp", 9000, 44, 1),
                ("Ivan", "Horvat", "Adria Marine", "HR", s.negotiation, referral, 75000, 91, 9),
                ("Lea", "Dubois", "Maison Lea", "FR", s.won, site, 18000, 88, 30),
                ("Pablo", "Ruiz", "Ruiz Hermanos", "ES", s.won, fair, 26000, 82, 45),
                ("Greta", "Lind", "Nordic Tiles", "SE", s.won, referral, 31000, 84, 60),
                ("Omar", "Haddad", "Cedar Trade", "FR", s.lost, site, 12000, 35, 50),
                ("Nora", "Keller", "Feld Logistics", "DE", s.new, fair, 14000, 52, 6),
                ("Paul", "Lambert", "Lambert Immo", "FR", s.new, site, 5000, 28, 12),
            )
        ]
        nora, *_, nora_again, paul = self.lead_rows
        self.marta = self.lead_rows[4]
        self.marta.phone = _PHONES[1]
        # The same person from another form: the pair on the duplicates page.
        nora.phone = nora_again.phone = "+44 7700 900175"
        nora_again.email = "nora.keller@post.example"
        # In the trash, ready to be restored.
        paul.deleted_at = self.ago(days=1)

    # ---------- sales ----------

    def deals(self) -> None:
        t = self.texts
        d, a = DealStage, NextActionType
        own = {"currency": Currency.EUR}
        self.open_deals = [
            self.add(
                Deal,
                **own,
                owner_id=self.user.id,
                team_id=self.teams[0].id,
                title=title,
                value=Decimal(value),
                stage=stage,
                probability=probability,
                expected_close_date=self.today + timedelta(days=close_in),
                customer_id=self.customers[c].id,
                company_id=self.customers[c].company_id,
                sort_index=index,
                next_action_type=action,
                next_action_at=_working_time(self.now, hours) if action else None,
                created_at=self.ago(days=14 + 5 * index),
                # The one without a next step has been still for a while.
                updated_at=self.ago(hours=3 * index) if action else self.ago(days=12),
            )
            for index, (title, value, stage, probability, c, close_in, action, hours) in enumerate(
                (
                    (t.flagship, 92000, d.negotiation, 75, 0, 2, a.call, 0),
                    (t.window_campaign, 27500, d.negotiation, 65, 3, 4, a.chase, -26),
                    (t.menu_glassware, 18600, d.proposal_sent, 50, 2, 6, a.proposal, 0),
                    (t.lobby_lights, 54000, d.proposal_sent, 45, 4, 12, a.meeting, 24),
                    (t.showroom_milan, 48000, d.qualified, 30, 1, 18, a.meeting, 48),
                    (t.retainer, 36000, d.qualified, 30, 0, 25, a.follow_up, 72),
                    (t.summer_terrace, 12400, d.new, 10, 3, 32, a.email, 24),
                    (t.atelier_paris, 21800, d.new, 10, 5, 40, None, 0),
                )
            )
        ]

        def closed(title: str, value: int, at: datetime, c: int, who: User, **more) -> Deal:
            return self.add(
                Deal,
                **own,
                owner_id=who.id,
                team_id=who.team_id or self.teams[0].id,
                title=title,
                value=Decimal(value),
                expected_close_date=at.date(),
                customer_id=self.customers[c].id,
                company_id=self.customers[c].company_id,
                next_action_type=None,
                next_action_at=None,
                created_at=at - timedelta(days=14 + 3 * c),
                updated_at=at,
                **more,
            )

        won = {"stage": d.won, "probability": 100}
        # A year of closed deals gives the revenue chart a shape.
        sellers = (self.user, self.davide, self.amelie)
        history = (14, 19, 16, 24, 21, 30, 27, 35, 29, 41, 38)
        for back, thousands in enumerate(reversed(history), 1):
            at = datetime.combine(_months_before(self.month, back), time(10), UTC)
            c = back % 4
            title = f"{self.customers[c].company} {at:%m/%y}"
            closed(title, thousands * 1000, at, c, sellers[back % 3], sort_index=20 + back, **won)

        # This month has one winner per person, and a loss, for the ranking.
        start = datetime.combine(self.month, time(), UTC)
        month = [start + (self.now - start) * share for share in (0.3, 0.5, 0.7, 0.8)]
        self.won_deals = [
            closed(
                f"{self.customers[c].company} {at:%m/%y}", value, at, c, who, sort_index=20, **won
            )
            for at, who, c, value in zip(
                month, sellers, (0, 2, 3), (24000, 17000, 11000), strict=False
            )
        ]
        closed(t.lost_deal, 15000, month[3], 5, self.amelie, stage=d.lost, probability=0)

    def quotes(self) -> None:
        t = self.texts
        own = {"owner_id": self.user.id}
        self.products = [
            self.add(Product, **own, name=name, sku=sku, type=kind, price=Decimal(price))
            for name, sku, kind, price in (
                (t.pendant_lamp, "LMP-01", ProductType.product, 420),
                (t.glass_panel, "GLS-02", ProductType.product, 1150),
                (t.installation_day, "SRV-01", ProductType.service, 780),
            )
        ]
        q = QuoteStatus
        flagship, _, glassware, lobby, showroom, *_ = self.open_deals
        self.quote_rows = []
        for n, (deal, status, valid_in, lines) in enumerate(
            (
                (flagship, q.accepted, 10, ((0, 80), (1, 40), (2, 12))),
                (glassware, q.sent, 9, ((1, 14), (2, 3))),
                (lobby, q.sent, -2, ((0, 90), (2, 20))),
                (showroom, q.draft, 21, ((0, 60), (1, 20))),
            ),
            1,
        ):
            subtotal = sum(self.products[p].price * qty for p, qty in lines)
            quote = self.add(
                Quote,
                **own,
                number=f"Q-{self.today.year}-{n:04d}",
                title=deal.title,
                status=status,
                currency=Currency.EUR,
                deal_id=deal.id,
                customer_id=deal.customer_id,
                valid_until=self.today + timedelta(days=valid_in),
                subtotal=subtotal,
                total=subtotal,
                sent_at=None if status == q.draft else self.ago(days=5),
                accepted_at=self.ago(days=1) if status == q.accepted else None,
                created_at=self.ago(days=10 - n),
            )
            self.quote_rows.append(quote)
            for i, (p, qty) in enumerate(lines):
                self.add(
                    QuoteLineItem,
                    quote_id=quote.id,
                    description=self.products[p].name,
                    quantity=Decimal(qty),
                    unit_price=self.products[p].price,
                    line_total=self.products[p].price * qty,
                    sort_index=i,
                )

    def contracts(self) -> None:
        t = self.texts
        supply, care = (
            self.add(
                DocumentTemplate,
                name=name,
                body=(
                    "{{ organization.name }} · {{ customer.company }}, {{ customer.name }}\n\n"
                    f"{terms}\n\n{{{{ organization.name }}}} · {{{{ customer.name }}}}"
                ),
                is_default=name == t.supply_template[0],
                created_by_user_id=self.user.id,
            )
            for name, terms in (t.supply_template, t.care_template)
        )
        s = ContractStatus
        flagship, _, _, _, showroom, *_ = self.open_deals
        quote = self.quote_rows[0]
        # The numbers are days from today: sent, signed, start and end.
        for n, (title, status, c, value, template, sent, signed, start, end) in enumerate(
            (
                (t.maintenance, s.active, 4, 9600, care, -160, -155, -150, 215),
                (t.spring_window, s.signed, 3, 14800, supply, -6, -3, 10, 70),
                (flagship.title, s.sent, 0, quote.total, supply, -1, None, 4, 34),
                (showroom.title, s.draft, 1, showroom.value, supply, None, None, 20, 80),
            ),
            1,
        ):
            customer = self.customers[c]
            effective, until = (self.today + timedelta(days=days) for days in (start, end))
            sent_at, signed_at = (
                self.now + timedelta(days=days) if days else None for days in (sent, signed)
            )
            contract = self.add(
                Contract,
                owner_id=self.user.id,
                number=f"C-{n:06d}",
                title=title,
                status=status,
                currency=Currency.EUR,
                value=Decimal(value),
                customer_id=customer.id,
                deal_id={s.sent: flagship.id, s.draft: showroom.id}.get(status),
                quote_id=quote.id if status == s.sent else None,
                applied_template_id=template.id,
                effective_date=effective,
                end_date=until,
                auto_renew=template is care,
                renewal_term_months=12 if template is care else None,
                body=render_merge(
                    template.body,
                    {
                        "organization.name": self.org.name,
                        "customer.name": f"{customer.first_name} {customer.last_name}",
                        "customer.company": customer.company or "",
                        "contract.title": title,
                        "contract.value": format_money(value, "EUR", self.language),
                        "contract.effective_date": format_date(effective, self.language),
                        "contract.end_date": format_date(until, self.language),
                    },
                ),
                sent_at=sent_at,
                signed_at=signed_at,
                activated_at=signed_at if status == s.active else None,
                created_at=(sent_at or self.now) - timedelta(days=1),
            )
            if status in (s.sent, s.signed):
                self.add(
                    SignatureRequest,
                    contract_id=contract.id,
                    provider="manual",
                    status=(SignatureStatus.signed if status == s.signed else SignatureStatus.sent),
                    signer_name=f"{customer.first_name} {customer.last_name}",
                    signer_email=customer.email,
                    sign_token=f"{self.org.id.hex}.{secrets.token_urlsafe(16)}",
                    owner_id=self.user.id,
                    sent_at=sent_at,
                    signed_at=signed_at,
                )

    # ---------- planning ----------

    def tasks(self) -> None:
        s, p = TaskStatus, TaskPriority
        self.task_rows = [
            self.add(
                Task,
                title=title,
                status=status,
                priority=priority,
                due_date=self.today + timedelta(days=due),
                assignee_id=who.id,
                customer_id=self.customers[c].id,
            )
            for title, (status, priority, due, c, who) in zip(
                self.texts.tasks,
                (
                    (s.todo, p.high, 0, 0, self.user),
                    (s.in_progress, p.high, 0, 2, self.user),
                    (s.todo, p.medium, 2, 4, self.user),
                    (s.todo, p.low, 3, 3, self.user),
                    (s.todo, p.medium, -1, 1, self.user),
                    (s.done, p.low, -2, 4, self.user),
                    (s.todo, p.medium, 4, 4, self.user),
                    (s.in_progress, p.high, 1, 0, self.davide),
                    (s.todo, p.medium, 6, 2, self.amelie),
                    (s.todo, p.low, 9, 1, self.davide),
                    (s.done, p.medium, -5, 4, self.amelie),
                    (s.todo, p.low, 13, 3, self.user),
                ),
                strict=True,
            )
        ]

    def goals(self) -> None:
        quarter = date(self.today.year, (self.today.month - 1) // 3 * 3 + 1, 1)
        g, m = GoalPeriod, GoalMetric
        for period, start, metric, target, owner, team in (
            (g.month, self.month, m.revenue, 60000, None, None),
            (g.month, self.month, m.deal_count, 2, self.davide.id, None),
            (g.quarter, quarter, m.revenue, 120000, None, self.teams[0].id),
            (g.year, date(self.today.year, 1, 1), m.revenue, 400000, None, None),
        ):
            self.add(
                SalesGoal,
                owner_id=owner,
                team_id=team,
                period=period,
                period_start=start,
                metric=metric,
                target=Decimal(target),
            )

    def labels(self) -> None:
        colors = ("#d97706", "#2563eb", "#059669", "#dc2626")
        vip, hospitality, retail, call_back = (
            self.add(Tag, name=name, color=color)
            for name, color in zip(self.texts.tags, colors, strict=True)
        )
        elena, luca, ines, sofia, *_ = self.customers
        glass, _, porto, brava = self.companies
        for tag, kind, entity in (
            (vip, "customer", elena),
            (vip, "company", glass),
            (vip, "deal", self.open_deals[0]),
            (hospitality, "customer", ines),
            (hospitality, "company", porto),
            (hospitality, "deal", self.open_deals[2]),
            (retail, "customer", sofia),
            (retail, "company", brava),
            (retail, "lead", self.marta),
            (call_back, "customer", luca),
            (call_back, "lead", self.lead_rows[1]),
        ):
            self.add(EntityTag, tag_id=tag.id, entity_type=kind, entity_id=entity.id)
        for name, kind, q in zip(
            self.texts.segments, ("lead", "customer"), ("Rossi", "Helvetia"), strict=True
        ):
            self.add(
                SavedSegment,
                name=name,
                entity_type=kind,
                filters={"q": q},
                created_by_id=self.user.id,
            )

    def timeline(self) -> None:
        t, kind = self.texts, ActivityType

        def happened(entity, what: ActivityType, at: datetime, content=None, who=None, **meta):
            self.add(
                Activity,
                actor_user_id=(who or self.user).id,
                entity_type=entity.__class__.__name__.lower(),
                entity_id=entity.id,
                type=what.value,
                content=content,
                metadata_json=json.dumps(meta) if meta else None,
                created_at=at,
            )

        path = [DealStage.new, DealStage.qualified, DealStage.proposal_sent, DealStage.negotiation]
        for deal in self.open_deals:
            happened(deal, kind.created, deal.created_at)
            steps = path[: path.index(deal.stage) + 1]
            for n, (before, after) in enumerate(pairwise(steps), 1):
                at = deal.created_at + timedelta(days=3 * n)
                happened(deal, kind.stage_change, at, **{"from": before.value, "to": after.value})
        for deal in self.won_deals:
            happened(deal, kind.created, deal.created_at)
        for deal in self.open_deals[:4]:
            happened(deal, kind.meeting, self.ago(days=3), t.meeting, self.davide)
            happened(deal, kind.call, self.ago(days=1, hours=2), t.call)
        for customer in self.customers:
            happened(customer, kind.created, self.ago(days=90))
            happened(customer, kind.email_sent, self.ago(days=8), t.email_sent, self.amelie)
            happened(customer, kind.email_received, self.ago(days=6), t.email_received)
        for lead in self.lead_rows:
            happened(lead, kind.created, lead.created_at)
            happened(
                lead,
                kind.ai_scored,
                min(lead.created_at + timedelta(minutes=4), self.now),
                score=lead.ai_score,
                priority=lead.ai_priority,
            )

        for entity, body, author in zip(
            (self.open_deals[0], self.customers[0], self.lead_rows[2]),
            t.notes,
            (self.user, self.davide, self.user),
            strict=True,
        ):
            self.add(
                Note,
                author_user_id=author.id,
                entity_type=entity.__class__.__name__.lower(),
                entity_id=entity.id,
                body=body,
                created_at=self.ago(days=2),
            )
            happened(entity, kind.note_added, self.ago(days=2), body, author)

    # ---------- channels ----------

    def inbox(self) -> None:
        account = self.add(
            WhatsAppAccount,
            # Not a number, so no real one can ever be routed here.
            phone_number_id=f"demo-{self.org.id.hex}",
            waba_id="demo",
            display_phone_number=ACCOUNT_PHONE,
            verified_name=self.org.name,
            access_token="demo",
            created_by_user_id=self.user.id,
        )
        elena, _, ines, sofia, *_ = self.customers
        marta = self.marta
        me = self.user.id
        for (name, phone, link, unread, assignee), texts, lines in zip(
            (
                ("Elena Vogel", elena.phone, {"customer_id": elena.id}, 2, me),
                ("Marta Rossi", marta.phone, {"lead_id": marta.id}, 1, None),
                ("Sofia Navarro", sofia.phone, {"customer_id": sofia.id}, 0, me),
                ("Ines Costa", ines.phone, {"customer_id": ines.id}, 0, self.amelie.id),
                ("Tomás Silva", _NEW_CONTACT_PHONE, {}, 1, me),
            ),
            self.texts.chats,
            _THREADS,
            strict=True,
        ):
            times = [self.ago(minutes=minutes) for _, minutes in lines]
            conversation = self.add(
                Conversation,
                account_id=account.id,
                contact_wa_id="".join(filter(str.isdigit, phone)),
                contact_name=name,
                last_message_at=times[-1],
                last_message_preview=texts[-1],
                last_inbound_at=max(
                    at for at, (way, _) in zip(times, lines, strict=True) if way is IN
                ),
                unread_count=unread,
                assignee_id=assignee,
                created_at=times[0],
                **({"lead_id": None, "customer_id": None} | link),
            )
            for text, at, (way, _) in zip(texts, times, lines, strict=True):
                self.add(
                    Message,
                    conversation_id=conversation.id,
                    wa_message_id=f"demo.{uuid.uuid4().hex}",
                    direction=way,
                    body=text,
                    status=MessageStatus.received if way is IN else MessageStatus.read,
                    sender_user_id=None if way is IN else me,
                    timestamp=at,
                    created_at=at,
                )

    def forms(self) -> None:
        for name, source, active, count, age in zip(
            self.texts.forms,
            (self.texts.sources[0], "Showroom", self.texts.sources[2]),
            (True, True, False),
            (37, 12, 58),
            (120, 45, 200),
            strict=True,
        ):
            self.add(
                WebForm,
                name=name,
                token=dead_form_token(),
                default_source=source,
                active=active,
                submission_count=count,
                created_by_user_id=self.user.id,
                created_at=self.ago(days=age),
            )
        self.add(
            ImportJob,
            created_by_user_id=self.user.id,
            entity_type=ImportEntityType.customer,
            status=ImportStatus.completed,
            filename=self.texts.import_file,
            content_type="text/csv",
            storage_key="",
            total_rows=len(self.customers),
            created_count=len(self.customers),
            created_at=self.ago(days=90),
            finished_at=self.ago(days=90),
        )

    def automations(self) -> None:
        t = self.texts
        when, do = AutomationTrigger, AutomationAction
        today, last_won = self.ago(hours=5), self.won_deals[-1].updated_at
        new_lead, won, _ = (
            self.add(
                AutomationRule,
                name=name,
                trigger=trigger,
                action=action,
                action_config=json.dumps({"title": title, **config}),
                enabled=enabled,
                run_count=runs,
                last_run_at=last,
                created_by_user_id=self.user.id,
            )
            for (name, title), (trigger, action, config, enabled, runs, last) in zip(
                t.automations,
                (
                    (when.lead_created, do.create_task, {"due_in_days": 1}, True, 24, today),
                    (when.deal_won, do.send_notification, {}, True, 9, last_won),
                    (when.lead_stale, do.create_task, {"stale_days": 10}, False, 0, None),
                ),
                strict=True,
            )
        )
        runs = [
            (new_lead, "lead", lead, t.task_created, min(lead.created_at, today))
            for lead in self.lead_rows[:3]
        ] + [(won, "deal", deal, t.notification_sent, deal.updated_at) for deal in self.won_deals]
        for rule, kind, entity, detail, at in runs:
            self.add(
                AutomationRun,
                rule_id=rule.id,
                idempotency_key=f"demo:{uuid.uuid4().hex}",
                status="success",
                entity_type=kind,
                entity_id=entity.id,
                detail=detail,
                created_at=at,
            )

    # ---------- what happened ----------

    def notifications(self) -> None:
        n = NotificationType
        won, moved, late = self.won_deals[1], self.open_deals[1], self.quote_rows[2]
        for (title, body), (kind, subject, link, actor, hours, read) in zip(
            self.texts.notifications,
            (
                (n.task_assigned, self.task_rows[6].title, "/tasks", self.davide, 2, False),
                (n.conversation_assigned, "", "/inbox", self.amelie, 0.1, False),
                (n.deal_stage_changed, moved.title, f"/pipeline/{moved.id}", self.amelie, 20, True),
                (n.deal_won, won.title, f"/pipeline/{won.id}", self.davide, 48, True),
                (n.automation, late.title, f"/quotes/{late.id}", None, 5, False),
            ),
            strict=True,
        ):
            at = self.ago(hours=hours)
            self.add(
                Notification,
                user_id=self.user.id,
                actor_user_id=actor.id if actor else None,
                type=kind.value,
                title=title,
                body=body or subject,
                link_url=link,
                read_at=at + timedelta(minutes=30) if read else None,
                created_at=at,
            )

    def history(self) -> None:
        deal, lead = self.open_deals[1], self.lead_rows[2]
        signed, quote, *_ = self.quote_rows
        for action, kind, entity, actor, hours, details in (
            ("deal.move", "deal", deal, self.amelie, 20, {"to": deal.stage.value}),
            ("lead.update", "lead", lead, self.user, 26, {"fields": ["stage"]}),
            ("contract.send", "contract", None, self.user, 24, {"number": "C-000003"}),
            ("quote.accept", "quote", signed, self.user, 25, {"number": signed.number}),
            ("task.create", "task", self.task_rows[6], self.davide, 2, None),
            ("lead.soft_delete", "lead", self.lead_rows[-1], self.user, 24, None),
            ("contract.sign", "contract", None, self.user, 72, {"number": "C-000002"}),
            ("quote.send", "quote", quote, self.user, 120, {"number": quote.number}),
            ("web_form.create", "web_form", None, self.user, 1080, None),
            ("customer.create", "customer", self.customers[0], self.user, 2160, None),
        ):
            self.add(
                AuditLog,
                actor_id=actor.id,
                action=action,
                entity_type=kind,
                entity_id=str(entity.id) if entity else None,
                metadata_json=json.dumps(details) if details else None,
                created_at=self.ago(hours=hours),
            )


def _working_time(now: datetime, hours: int) -> datetime:
    """The end of today for "now", so the action is still ahead of the visitor."""
    if hours == 0:
        return datetime.combine(now.date(), time(21, 30), UTC)
    return now + timedelta(hours=hours)


def _months_before(first: date, months: int) -> date:
    index = first.year * 12 + first.month - 1 - months
    return date(index // 12, index % 12 + 1, 1)
