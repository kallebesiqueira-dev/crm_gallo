import enum
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.crypto import EncryptedSecret
from app.database import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    manager = "manager"
    sales_agent = "sales_agent"
    support_agent = "support_agent"
    client = "client"


class LeadStage(str, enum.Enum):
    new = "new"
    contacted = "contacted"
    qualified = "qualified"
    proposal_sent = "proposal_sent"
    negotiation = "negotiation"
    won = "won"
    lost = "lost"


class DealStage(str, enum.Enum):
    new = "new"
    qualified = "qualified"
    proposal_sent = "proposal_sent"
    negotiation = "negotiation"
    won = "won"
    lost = "lost"


class Currency(str, enum.Enum):
    EUR = "EUR"
    CHF = "CHF"
    USD = "USD"
    GBP = "GBP"


class NextActionType(str, enum.Enum):
    call = "call"
    whatsapp = "whatsapp"
    email = "email"
    proposal = "proposal"
    meeting = "meeting"
    follow_up = "follow_up"
    contract = "contract"
    chase = "chase"
    other = "other"


class GoalPeriod(str, enum.Enum):
    month = "month"
    quarter = "quarter"
    year = "year"


class GoalMetric(str, enum.Enum):
    # What the target counts: closed-won revenue (EUR) or number of won deals.
    revenue = "revenue"
    deal_count = "deal_count"


class AutomationTrigger(str, enum.Enum):
    """What fires an automation rule.

    The event-family members map 1:1 to `app.events.EventType` slugs —
    the wildcard outbox subscriber (`app.automations.run_event_automations`)
    matches a fired event's type to rules carrying the same trigger. The
    `lead_stale` member is the lone TIME-based trigger: it has no outbox
    event, it's evaluated by the `scan_stale_leads` cron instead.
    """

    lead_created = "lead_created"
    deal_created = "deal_created"
    deal_won = "deal_won"
    deal_lost = "deal_lost"
    deal_stage_changed = "deal_stage_changed"
    customer_created = "customer_created"
    # Time-based but outbox-backed: the worker's daily sweep emits
    # `task.overdue` once per (task, due_date) — see EventType.
    task_overdue = "task_overdue"
    user_invited = "user_invited"
    # Time-based: a lead with no update for N days (config `stale_days`).
    lead_stale = "lead_stale"


class AutomationAction(str, enum.Enum):
    """What an automation rule does when it fires.

    All three are fully internal (no external/paid dependency): spawn a
    follow-up Task, drop an in-app Notification on the owner's bell, or
    auto-advance a deal's stage. Email dispatch is a deliberate later
    slice — it needs the templated-email surface and recipient
    resolution, so it's kept out of v1 rather than half-built.
    """

    create_task = "create_task"
    send_notification = "send_notification"
    change_stage = "change_stage"


class CustomFieldType(str, enum.Enum):
    """The shapes a per-org custom field can take. The value drives both
    server-side coercion/validation (`app/custom_fields.py`) and the
    widget the frontend renders. `select`/`multiselect` consult the
    definition's `options` list; everything else ignores it."""

    text = "text"
    textarea = "textarea"
    number = "number"
    date = "date"
    boolean = "boolean"
    select = "select"
    multiselect = "multiselect"
    url = "url"
    email = "email"


class TaskStatus(str, enum.Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class TaskPriority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class QuoteStatus(str, enum.Enum):
    """Lifecycle of a quote/proposal (ADR-016).

    State machine (enforced in `app/api/quotes.py`):
        draft ──send──▶ sent ──accept──▶ accepted
                          │  └─decline──▶ declined
                          └────expire──▶ expired
    `draft` is the only editable state. Once sent the document is
    immutable — a "resend with changes" clones it into a new version
    (the old row keeps its terminal state and points at the new one
    via `superseded_by`).
    """

    draft = "draft"
    sent = "sent"
    accepted = "accepted"
    declined = "declined"
    expired = "expired"


class ContractStatus(str, enum.Enum):
    """Lifecycle of a contract / agreement (ADR-016).

    State machine (enforced in `app/api/contracts.py`):
        draft ──send──▶ sent ──sign──▶ signed ──activate──▶ active
                                          │                    │
                                          └───terminate────────┴──▶ terminated
        active ──(time)──▶ expired   (set by a future cron, no endpoint)

    `draft` is the only editable state. Once sent the agreement is
    immutable — a "re-issue with changes" clones it into a new version
    (the old row keeps its terminal state and points at the new one via
    `superseded_by`), exactly like Quote. `terminate` is the early-exit
    path from a signed or active contract; `expired` is the natural
    end-of-term state (reached by a scheduled sweep, mirroring how a
    quote expires — there is no manual transition for it).
    """

    draft = "draft"
    sent = "sent"
    signed = "signed"
    active = "active"
    terminated = "terminated"
    expired = "expired"


class DocumentType(str, enum.Enum):
    """The kind of document a merge-field template targets (ADR-016).

    Only `contract` is wired today (templates seed `Contract.body`);
    the enum exists so quote / invoice templates can be added later
    without a schema change to the discriminator.
    """

    contract = "contract"


class ImportEntityType(str, enum.Enum):
    """Which CRM entity a bulk import targets (ADR-016 imports slice).

    Only the two contact-shaped entities are importable today — they
    carry the email/phone keys the dedupe logic matches on. Deals/tasks
    would need a customer-linkage resolution step, deferred.
    """

    lead = "lead"
    customer = "customer"


class ImportMode(str, enum.Enum):
    """How a row that matches an existing record is handled.

    `create`  — matched rows are skipped (insert-only; safest default).
    `upsert`  — matched rows have their non-empty columns updated.
    Match key is `(org, lower(email))` first, then normalised phone.
    """

    create = "create"
    upsert = "upsert"


class ImportStatus(str, enum.Enum):
    """Lifecycle of an import job (driven by the `process_import` worker).

        pending ──▶ processing ──▶ completed
                                └▶ failed   (fatal parse/read error)

    A `completed` job may still carry per-row errors in `error_report` —
    `failed` is reserved for a whole-file failure (unreadable, unknown
    columns, empty), where nothing was imported.
    """

    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class SignatureStatus(str, enum.Enum):
    """Lifecycle of an e-signature request / envelope (ADR-016).

    State machine (enforced in `app/api/signatures.py`):
        drafted ──send──▶ sent ──view──▶ viewed ──sign──▶ signed (terminal)
                            │               │
                            └────decline────┴──▶ declined (terminal)
        (drafted|sent|viewed) ──cancel──▶ cancelled (terminal)

    `signed` is the completion state — all required parties have signed.
    A separate `countersigned` is reserved for a future counter-signature
    step (org signs after the customer) and is not yet reachable, mirroring
    how `QuoteStatus.expired` is declared ahead of its transition.
    """

    drafted = "drafted"
    sent = "sent"
    viewed = "viewed"
    signed = "signed"
    countersigned = "countersigned"
    declined = "declined"
    cancelled = "cancelled"


class Plan(str, enum.Enum):
    free = "free"
    standard = "standard"
    business = "business"
    premium = "premium"


class BillingCycle(str, enum.Enum):
    monthly = "monthly"
    yearly = "yearly"


class ApiKeyScope(str, enum.Enum):
    """Coarse-grained permission a Public-API key carries.

    `read`  — GET only (idempotent, safe verbs).
    `write` — everything `read` can do, plus create/update/delete.
    A key stores a SET of scopes (`["read"]` or `["read","write"]`);
    the bearer dependency maps the request's HTTP method to the scope
    it requires. Intentionally coarse for v1 — per-resource scopes
    (`leads:read`) can be added later without a schema change since
    scopes live in a JSON column, not a Postgres enum.
    """

    read = "read"
    write = "write"


# SoftDeleteMixin moved to `app.mixins` to break a circular import
# (database.py needs the mixin class to wire its global filter event;
# models.py needs Base from database.py). Re-exported here so any
# existing `from app.models import SoftDeleteMixin` keeps working.
from app.mixins import SoftDeleteMixin  # noqa: E402

DEMO_EMAIL_DOMAIN = "demo.gallo-crm.dev"
SHARED_DEMO_EMAIL = "demo@gallo-crm.dev"


class Organization(Base):
    """A tenant. Owns billing, subscriptions, and every domain entity
    (leads, customers, deals, tasks). Created on first sign-up and via
    the invite/onboarding flows. Stripe sees one Customer per Organization
    — seats are users within the org, not separate Stripe customers.
    """

    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    # URL-friendly identifier — used in future org-scoped routes and as
    # a stable handle in logs. Unique across the install.
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    # Billing — these will MOVE here from User once every endpoint that
    # reads user.plan is refactored. For now both Organization and User
    # carry the columns; the org is the source of truth for new code.
    plan: Mapped[Plan] = mapped_column(
        Enum(Plan), default=Plan.free, server_default=Plan.free.value, nullable=False
    )
    billing_cycle: Mapped[BillingCycle] = mapped_column(
        Enum(BillingCycle),
        default=BillingCycle.monthly,
        server_default=BillingCycle.monthly.value,
        nullable=False,
    )
    plan_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    plan_renewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    plan_canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    trial_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    stripe_customer_id: Mapped[str | None] = mapped_column(String(255), index=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255), index=True)

    # GDPR retention policy (plan.md §5): months of lead inactivity
    # after which the worker's daily sweep anonymizes the record
    # (same erasure mechanics as POST /forget — see app/api/gdpr.py).
    # NULL = retention off, the safe default; admins opt in.
    retention_months: Mapped[int | None] = mapped_column(Integer)

    # Default currency for NEW deals/quotes (plan.md §6). Only fills
    # the gap when the create payload omits the field — an explicitly
    # sent currency always wins (model_fields_set check in the
    # endpoints). Display-only across the app: no FX conversion.
    default_currency: Mapped[Currency] = mapped_column(
        Enum(Currency),
        default=Currency.EUR,
        server_default=Currency.EUR.value,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    memberships: Mapped[list["OrgMembership"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )


class OrgInvite(Base):
    """A pending invitation for an email to join an Organization.

    Generated by an org admin, carries the role the invitee will get on
    accept. The `token` is the URL-safe handle delivered out-of-band
    (email today is just a stdout log; real SMTP comes in P1 auth
    hardening). `accepted_at` is the single-use marker — once set the
    token is dead. `expires_at` defaults to +7 days at insert time.
    """

    __tablename__ = "org_invites"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), nullable=False)
    # URL-safe token, ~43 chars from secrets.token_urlsafe(32). Unique
    # globally so an exposed token can be looked up directly without
    # needing the org slug in the URL.
    token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    organization: Mapped[Organization] = relationship()


class PasswordResetToken(Base):
    """Single-use, time-bounded credential for the forgot-password flow.

    The token (URL-safe, ~43 chars from `secrets.token_urlsafe(32)`) is
    delivered to the user out-of-band — today via the dev log line
    `password_reset.dispatched url=…`, eventually via SMTP. Possession
    of a valid (not-expired, not-used) token authorises one password
    change for the bound user.

    Burning: `used_at` is set on successful reset; any further attempt
    with the same token returns 410 Gone.
    """

    __tablename__ = "password_reset_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EmailVerificationToken(Base):
    """Single-use, time-bounded credential for the email-verification flow.

    Mirrors `PasswordResetToken` exactly. Minted on self-registration for
    every user that is NOT auto-verified (i.e. not the first user, not an
    invitee). The token (URL-safe, ~43 chars from `secrets.token_urlsafe(32)`)
    is delivered out-of-band — today via the dev log line
    `email_verification.dispatched url=…`, eventually via SMTP. Possession
    of a valid (not-expired, not-used) token marks the bound user's email
    verified, which is the precondition for logging in.

    Burning: `used_at` is set once the email is confirmed; any further
    attempt with the same token returns 410 Gone.
    """

    __tablename__ = "email_verification_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MfaBackupCode(Base):
    """Single-use one-time recovery code for the TOTP MFA flow.

    Ten codes are generated when MFA is enabled. They cover the
    "authenticator app is lost / phone died" path: a user submits a
    code to /mfa/verify instead of a TOTP, and it's burned on use.
    The plaintext code is shown to the user ONCE at enable time and
    never persisted — we store only a bcrypt hash, same model as
    passwords. Listing codes after enable returns just the count of
    remaining (unused) codes, never the codes themselves.
    """

    __tablename__ = "mfa_backup_codes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OrgMembership(Base):
    """Many-to-many junction between User and Organization. Each row holds
    the user's role inside that org — so the same user can be admin in
    one org and sales_agent in another. The composite PK guarantees one
    membership row per (user, org) pair.
    """

    __tablename__ = "org_memberships"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="memberships")
    organization: Mapped[Organization] = relationship(back_populates="memberships")


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    # `role` is the LEGACY single-tenant role — kept while we migrate every
    # callsite to OrgMembership.role. Will be dropped in a follow-up.
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole), default=UserRole.sales_agent, nullable=False
    )
    locale: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    # Preferred display currency for money figures across the UI (reports,
    # dashboards, stats). Display-only: the frontend converts EUR-canonical
    # figures client-side using the live rates from /api/fx/rates. Stored
    # amounts never change (ADR-015). Defaults to EUR.
    display_currency: Mapped[Currency] = mapped_column(
        Enum(Currency),
        default=Currency.EUR,
        server_default=Currency.EUR.value,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Profile photo — S3 object key; served to clients via a fresh presigned URL.
    avatar_key: Mapped[str | None] = mapped_column(String(512))
    # Email verification (anti-abuse on the Free tier). Self-signups land
    # with `email_verified=False` and must click the link in their
    # verification email before they can log in. The very first user (the
    # install founder) and invited users — who already proved control of
    # their inbox via the invite link — are created verified. Existing
    # rows are grandfathered verified by the migration's server_default
    # (true), which is then cleared so new rows fall back to this model
    # default (False).
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # TOTP MFA. `mfa_secret` is the base32 shared secret bound to the
    # user's authenticator app, encrypted at rest via `EncryptedSecret`
    # (Fernet) so a DB dump can't be used to clone authenticators — see
    # app/crypto.py. Plaintext in Python, ciphertext in the column (hence
    # the width: a Fernet token of a 32-byte secret is ~140 chars).
    # Populated when /setup runs; only honoured when `mfa_enabled` is
    # True. `mfa_enrolled_at` records the moment the user finished
    # /enable so audit traces have a timestamp.
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_secret: Mapped[str | None] = mapped_column(EncryptedSecret(255))
    mfa_enrolled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Which org the user is currently working in. Set on login from the
    # first membership; the user can switch via PATCH /me. Null when the
    # user has zero memberships (shouldn't happen post-migration, but
    # SET NULL avoids a circular FK problem at cascade-delete time).
    last_active_org_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
    )

    # Billing fields used to live here in the single-tenant era; they now
    # live on `Organization` (see ADR-013). The migration that dropped
    # them is `<revision>_drop_user_billing_columns`.

    # Optional team membership. A user can belong to at most one team
    # in v1 (a many-to-many junction is a follow-up if real customers
    # need cross-team users). `SET NULL` on team delete so wiping a
    # team doesn't orphan its members.
    team_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id", ondelete="SET NULL"),
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    leads: Mapped[list["Lead"]] = relationship(back_populates="owner")
    deals: Mapped[list["Deal"]] = relationship(back_populates="owner")
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="assignee", foreign_keys="Task.assignee_id"
    )
    memberships: Mapped[list[OrgMembership]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def is_demo(self) -> bool:
        """Belongs to an anonymous demo visitor, or to the shared demo account
        of scripts/seed_demo.py, whose password is public."""
        return self.email.endswith(f"@{DEMO_EMAIL_DOMAIN}") or self.email == SHARED_DEMO_EMAIL


class Lead(SoftDeleteMixin, Base):
    __tablename__ = "leads"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Tenant scope — NOT NULL after backfill. Every query MUST filter by
    # this column; RLS will enforce defense-in-depth in a later iteration.
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    first_name: Mapped[str] = mapped_column(String(120), nullable=False)
    last_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    phone: Mapped[str | None] = mapped_column(String(50))
    company: Mapped[str | None] = mapped_column(String(255))
    industry: Mapped[str | None] = mapped_column(String(120))
    country: Mapped[str | None] = mapped_column(String(2))
    company_size: Mapped[int | None] = mapped_column(Integer)
    budget: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    source: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)

    # Optional B2B account link (the structured counterpart to the
    # free-text `company` string above). SET NULL so deleting an account
    # doesn't take its leads with it.
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="SET NULL"),
        index=True,
    )

    # Per-org schema extension — values keyed by CustomFieldDefinition.key.
    # See app/custom_fields.py for validation/coercion.
    custom_fields: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )

    stage: Mapped[LeadStage] = mapped_column(Enum(LeadStage), default=LeadStage.new, nullable=False)
    # Optional team scope — when set, the lead shows up under that
    # team's filtered list view. `SET NULL` on team delete so the
    # lead doesn't disappear when a team is wound down.
    team_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id", ondelete="SET NULL"),
        index=True,
    )

    ai_score: Mapped[int | None] = mapped_column(Integer)
    ai_priority: Mapped[str | None] = mapped_column(String(20))
    ai_next_action: Mapped[str | None] = mapped_column(Text)
    ai_conversion_probability: Mapped[float | None] = mapped_column(Float)
    ai_risk_analysis: Mapped[str | None] = mapped_column(Text)
    ai_scored_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    owner: Mapped[User | None] = relationship(back_populates="leads")

    # GDPR consent tracking
    contact_consent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    consent_source: Mapped[str | None] = mapped_column(
        Enum(
            "web_form",
            "import",
            "manual",
            "whatsapp",
            "api",
            "other",
            name="consentsource",
            create_type=False,
        ),
        nullable=True,
    )

    # Optimistic locking — bumped on every PATCH; clients echo current
    # value as `If-Match: <version>` to detect lost updates.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Customer(SoftDeleteMixin, Base):
    __tablename__ = "customers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    first_name: Mapped[str] = mapped_column(String(120), nullable=False)
    last_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    phone: Mapped[str | None] = mapped_column(String(50))
    company: Mapped[str | None] = mapped_column(String(255))
    industry: Mapped[str | None] = mapped_column(String(120))
    country: Mapped[str | None] = mapped_column(String(2))
    address: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)
    avatar_key: Mapped[str | None] = mapped_column(String(512))

    # Optional B2B account link (structured counterpart to free-text
    # `company`). SET NULL on account delete.
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="SET NULL"),
        index=True,
    )

    # Per-org schema extension — see app/custom_fields.py.
    custom_fields: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )

    ai_summary: Mapped[str | None] = mapped_column(Text)
    ai_summary_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    deals: Mapped[list["Deal"]] = relationship(back_populates="customer")

    # GDPR consent tracking
    contact_consent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    consent_source: Mapped[str | None] = mapped_column(
        Enum(
            "web_form",
            "import",
            "manual",
            "whatsapp",
            "api",
            "other",
            name="consentsource",
            create_type=False,
        ),
        nullable=True,
    )

    # Optimistic locking — see Deal.version. Bumped on every PATCH;
    # clients echo it as `If-Match`. Header optional in v1.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Deal(SoftDeleteMixin, Base):
    __tablename__ = "deals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"), nullable=False)
    currency: Mapped[Currency] = mapped_column(Enum(Currency), default=Currency.EUR, nullable=False)
    stage: Mapped[DealStage] = mapped_column(Enum(DealStage), default=DealStage.new, nullable=False)
    probability: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    expected_close_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    # Optional team scope (see Lead.team_id for the rationale).
    team_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id", ondelete="SET NULL"),
        index=True,
    )

    # Soft ordering inside a stage column for kanban drag-drop.
    sort_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Optimistic locking — bumped on every mutation. Clients send the
    # current value as `If-Match: <version>` on PATCH/move; mismatch
    # returns 409. Mitigates the silent-overwrite class of bugs when
    # two sales reps edit the same deal during a meeting. v1 ships
    # with the header OPTIONAL (logs a warning if missing) so a
    # frontend rollout doesn't have to land in lockstep.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL")
    )
    customer: Mapped[Customer | None] = relationship(back_populates="deals")

    # Optional B2B account link. SET NULL on account delete.
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="SET NULL"),
        index=True,
    )

    # Per-org schema extension — see app/custom_fields.py.
    custom_fields: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )

    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    owner: Mapped[User | None] = relationship(back_populates="deals")

    next_action_type: Mapped[NextActionType | None] = mapped_column(
        Enum(
            "call",
            "whatsapp",
            "email",
            "proposal",
            "meeting",
            "follow_up",
            "contract",
            "chase",
            "other",
            name="nextactiontype",
            create_type=False,
        ),
        nullable=True,
    )
    next_action_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Company(SoftDeleteMixin, Base):
    """A B2B account / organisation a contact belongs to.

    Distinct from `Organization` (the CRM tenant): a Company is one of the
    tenant's *customers'* companies — the "account" half of the classic
    account/contact split. `Customer` stays the person; `Company` is the
    firm they work for. Leads, Customers, and Deals carry a nullable
    `company_id` so they can be rolled up under one account.
    """

    __tablename__ = "companies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    industry: Mapped[str | None] = mapped_column(String(120))
    website: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(50))
    email: Mapped[str | None] = mapped_column(String(255))
    country: Mapped[str | None] = mapped_column(String(2))
    address: Mapped[str | None] = mapped_column(Text)
    size: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)
    avatar_key: Mapped[str | None] = mapped_column(String(512))

    # Per-org schema extension — see app/custom_fields.py.
    custom_fields: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )

    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    # Optimistic locking — see Deal.version. Bumped on every PATCH;
    # clients echo it as `If-Match`.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ProductType(str, enum.Enum):
    product = "product"
    service = "service"


class Product(SoftDeleteMixin, Base):
    """A catalog item — a product or service the tenant sells. Referenced by
    quotes/contracts later (line items are a follow-up). Org-scoped tenant
    table: RLS ENABLE + FORCE + the standard GUC policy (see the migration)."""

    __tablename__ = "products"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    sku: Mapped[str | None] = mapped_column(String(64), index=True)
    type: Mapped[ProductType] = mapped_column(
        Enum(ProductType, name="producttype"),
        nullable=False,
        default=ProductType.product,
    )
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="EUR", server_default="EUR"
    )
    unit: Mapped[str | None] = mapped_column(String(32))
    active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class CustomFieldDefinition(SoftDeleteMixin, Base):
    """A per-org schema extension: one user-defined field on one entity
    type (lead / customer / deal / company).

    The actual values live in a JSONB `custom_fields` column on each
    target entity, keyed by this row's `key`. Definitions are admin-
    managed; `key` is an immutable slug (stable across label renames) so
    stored values never orphan. `(organization_id, entity_type, key)` is
    unique among live rows.
    """

    __tablename__ = "custom_field_definitions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # One of the ENTITY_* slugs in app/custom_fields.py
    # (lead / customer / deal / company).
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # Immutable machine slug used as the JSONB key on the target entity.
    key: Mapped[str] = mapped_column(String(60), nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    field_type: Mapped[CustomFieldType] = mapped_column(Enum(CustomFieldType), nullable=False)
    # Choices for select / multiselect; ignored for other types.
    options: Mapped[list | None] = mapped_column(JSONB)
    required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Display order within the entity's form / detail panel.
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Tag(SoftDeleteMixin, Base):
    """An org-defined label that can be attached to any taggable entity.

    Tags are flat (no hierarchy) and org-scoped; `(organization_id,
    lower(name))` is unique among live rows. Attachments live in the
    polymorphic `entity_tags` join — see `EntityTag`. Deleting a tag
    soft-deletes the row and the API hard-removes its join rows so no
    chip orphans linger on entities.
    """

    __tablename__ = "tags"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    # Hex colour for the chip, e.g. "#64748b".
    color: Mapped[str] = mapped_column(String(7), nullable=False, default="#64748b")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class EntityTag(Base):
    """Polymorphic join attaching one `Tag` to one entity instance.

    `entity_type` is one of the ENTITY_TYPES slugs in app/tags.py
    (lead / customer / deal / company); `entity_id` is that row's UUID.
    Hard-deleted on untag — there's no soft-delete here, an attachment
    either exists or it doesn't. `(tag_id, entity_type, entity_id)` is
    unique. `organization_id` is denormalised for RLS + fast lookups.
    """

    __tablename__ = "entity_tags"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tag_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tags.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SavedSegment(SoftDeleteMixin, Base):
    """A named, stored filter over one entity type ("smart list").

    `filters` is an opaque JSON blob the frontend writes + interprets
    (field/operator/value clauses); the backend stores it verbatim. Per
    org + entity_type; `created_by_id` records the author (SET NULL on
    user delete so a segment outlives its creator).
    """

    __tablename__ = "saved_segments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    filters: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}", nullable=False)
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Quote(SoftDeleteMixin, Base):
    """A versioned quote / proposal (ADR-016).

    Polymorphic-ish links: a quote optionally hangs off a Deal and/or a
    Customer (both nullable FK, SET NULL on delete) so it can be raised
    from a pipeline deal or directly for a customer. Totals are computed
    server-side from the line items (never trusted from the client).

    Versioning: `number` is the human-facing identifier (e.g. `Q-000007`),
    stable across revisions; `version` increments each time the quote is
    re-issued. Re-issuing a `sent` quote clones it into `version + 1` as a
    fresh `draft`; the prior row keeps its terminal status and sets
    `superseded_by` to the new row. `(organization_id, number, version)`
    is unique — never two live revisions with the same pair.

    `draft` is the only mutable status; the state machine lives in
    `app/api/quotes.py`. Soft-deletable like every tenant entity.
    """

    __tablename__ = "quotes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    deal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("deals.id", ondelete="SET NULL"), index=True
    )
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), index=True
    )

    number: Mapped[str] = mapped_column(String(40), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[QuoteStatus] = mapped_column(
        Enum(QuoteStatus), default=QuoteStatus.draft, nullable=False
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    currency: Mapped[Currency] = mapped_column(Enum(Currency), default=Currency.EUR, nullable=False)
    valid_until: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)

    # Money columns are server-computed (recompute_totals in
    # app/services/quotes.py). Stored as Numeric/Decimal — never float —
    # so per-line rounding + summation are exact (ADR-015 / TD-30).
    # `tax_rate` is a percentage (e.g. 22.000 for the standard Italian IVA);
    # tax_amount = q2(subtotal * tax_rate / 100).
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"), nullable=False)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(6, 3), default=Decimal("0"), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0"), nullable=False
    )
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"), nullable=False)

    # Revision chain: the prior version points forward to its replacement.
    superseded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("quotes.id", ondelete="SET NULL")
    )

    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    # Lifecycle timestamps — set as the quote transitions.
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    declined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    line_items: Mapped[list["QuoteLineItem"]] = relationship(
        back_populates="quote",
        cascade="all, delete-orphan",
        order_by="QuoteLineItem.sort_index",
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class QuoteLineItem(Base):
    """A single line on a quote. Belongs to exactly one quote version —
    cloning a quote into a new version deep-copies its line items.

    Carries `organization_id` (denormalised from the parent quote) so it
    can be RLS-scoped directly, keeping the "every tenant table enforces
    org isolation at the row level" invariant rather than relying on the
    join to `quotes` (avoids a TD-42-style gap). Not soft-deletable: a
    line is part of an immutable sent document, or freely
    editable/removable while the parent is still a draft.
    """

    __tablename__ = "quote_line_items"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quote_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quotes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    # quantity allows fractional units (e.g. 2.5 hours); the money
    # columns are Numeric/Decimal so quantity * unit_price is exact.
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("1"), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0"), nullable=False
    )
    # line_total = q2(quantity * unit_price); recomputed server-side.
    line_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0"), nullable=False
    )
    sort_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    quote: Mapped[Quote] = relationship(back_populates="line_items")


class Contract(SoftDeleteMixin, Base):
    """A versioned contract / agreement (ADR-016).

    The formal agreement that follows an accepted quote. Distinct from
    Quote on purpose — it is NOT a re-itemised quote clone:

      * It carries a **term** (`effective_date` / `end_date`), optional
        **auto-renewal** (`auto_renew` + `renewal_term_months`), and a
        free-text **terms body** — the things a quote does not have.
      * It stores a single `value` (the agreed amount) rather than line
        items; the itemisation lives on the source quote (`quote_id`).
        The merge-field template engine (admin-editable terms with line
        roll-up) is a separate backlog item.

    Links: optional `quote_id` (the quote it was generated from),
    `customer_id`, and `deal_id` — all nullable FK SET NULL.

    Versioning + lifecycle mirror Quote: `number` (e.g. `C-000007`) is
    stable across revisions, `version` increments on re-issue, and
    `(organization_id, number, version)` is unique. `draft` is the only
    mutable status; the state machine lives in `app/api/contracts.py`.
    Soft-deletable + RLS like every tenant entity.
    """

    __tablename__ = "contracts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quote_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("quotes.id", ondelete="SET NULL"), index=True
    )
    deal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("deals.id", ondelete="SET NULL"), index=True
    )
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), index=True
    )

    number: Mapped[str] = mapped_column(String(40), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[ContractStatus] = mapped_column(
        Enum(ContractStatus), default=ContractStatus.draft, nullable=False
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    currency: Mapped[Currency] = mapped_column(Enum(Currency), default=Currency.EUR, nullable=False)
    # The agreed contract value. Decimal/Numeric — never float (ADR-015).
    value: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"), nullable=False)

    # The term + renewal — what makes a contract a contract.
    effective_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    renewal_term_months: Mapped[int | None] = mapped_column(Integer)

    body: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    # Provenance: the template (if any) whose rendered output seeded
    # `body`. The render is materialised at apply-time — `body` is frozen
    # text, NOT late-bound — so this is for traceability only and survives
    # the template being later edited or deleted (SET NULL).
    applied_template_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("document_templates.id", ondelete="SET NULL")
    )

    # Revision chain: the prior version points forward to its replacement.
    superseded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("contracts.id", ondelete="SET NULL")
    )

    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    # Lifecycle timestamps — set as the contract transitions.
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terminated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class DocumentTemplate(SoftDeleteMixin, Base):
    """A reusable, admin-authored document body with merge fields (ADR-016).

    The `body` is free text containing allow-listed `{{ token }}`
    placeholders (e.g. `{{ customer.name }}`, `{{ contract.value }}`,
    `{{ line_items }}`). Applying a template to a draft contract
    resolves those tokens against the contract's context and writes the
    rendered string into `Contract.body` — a one-shot materialisation,
    not a live binding. The token catalog + render live in
    `app/documents/merge.py`; substitution is plain regex against a
    resolved string map (NO expression eval — the body is operator-
    authored legal text, so SSTI is out of scope by construction).

    Org-scoped + RLS + soft-deletable like every tenant entity. One
    template may be flagged `is_default` per (org, doc_type) — enforced
    in the API, not the schema, since toggling is a mutate.
    """

    __tablename__ = "document_templates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    doc_type: Mapped[DocumentType] = mapped_column(
        Enum(DocumentType), default=DocumentType.contract, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ImportJob(Base):
    """One bulk-import run of a CSV/XLSX file into leads or customers.

    The HTTP layer uploads the file to S3 and creates this row in
    `pending`; the `process_import` worker job downloads it, parses +
    validates row-by-row, dedupes against existing records, and writes
    back the outcome counters + a capped per-row `error_report`. The SPA
    polls `GET /api/imports/{id}` until `status` is terminal.

    Org-scoped + RLS like every tenant table. NOT soft-deletable — an
    import job is an operational record (think: a receipt), not a CRM
    entity a user trashes/restores; a retention prune is the eventual
    cleanup path, not the trash bin.

    `error_report` is a JSONB list of `{row, field, message}` objects,
    capped (see the worker) so a 50k-row file that's wrong on every line
    can't bloat the row to megabytes.
    """

    __tablename__ = "import_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )

    entity_type: Mapped[ImportEntityType] = mapped_column(Enum(ImportEntityType), nullable=False)
    mode: Mapped[ImportMode] = mapped_column(
        Enum(ImportMode), default=ImportMode.create, nullable=False
    )
    status: Mapped[ImportStatus] = mapped_column(
        Enum(ImportStatus), default=ImportStatus.pending, nullable=False
    )

    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)

    total_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skipped_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # List[{row:int, field:str|None, message:str}] — capped in the worker.
    error_report: Mapped[list | None] = mapped_column(JSONB)
    # Set only on a whole-file failure (unreadable / unknown columns).
    error_message: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SignatureRequest(SoftDeleteMixin, Base):
    """An e-signature envelope raised against a Quote or a Contract (ADR-016).

    A request asks one external signer (the customer) to sign a document —
    a sent quote or a sent contract. Signing is delegated to a
    `SignatureProvider` (`app/signing/providers.py`): the dev/low-stakes
    `manual` provider signs in-app via an opaque `sign_token` link; the
    `skribble`/`scrive` adapters delegate to a QES/eIDAS vendor and report
    completion back through the inbound webhook receiver. A homegrown
    click-to-accept is NOT a qualified signature — the provider seam is what
    keeps the upgrade to QES a config change, not a rewrite.

    The signed document is referenced by exactly ONE of `quote_id` /
    `contract_id` — both nullable FKs with `ON DELETE CASCADE`, guarded by a
    DB CHECK so a request always points at precisely one document. Typed FKs
    (rather than a polymorphic `entity_type`/`entity_id`) preserve referential
    integrity for the legal-signature record and let the completion side
    effect stay typed.

    Tenant-scoped with RLS + a denormalised `organization_id` (same invariant
    as `quote_line_items` — every tenant table isolates at the row level
    rather than via a join). Soft-deletable so it lands in the trash bin like
    every other tenant entity.

    Completion side effect (see `app/api/signatures.py`): signing a request
    whose quote is still `sent` transitions that quote to `accepted` (a signed
    quote IS an acceptance); signing a request whose contract is still `sent`
    transitions that contract to `signed`.
    """

    __tablename__ = "signature_requests"
    __table_args__ = (
        # Exactly one document link is set — a request signs a quote XOR a
        # contract, never both, never neither.
        CheckConstraint(
            "(quote_id IS NOT NULL) <> (contract_id IS NOT NULL)",
            name="ck_signature_requests_one_document",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quote_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quotes.id", ondelete="CASCADE"),
        index=True,
    )
    contract_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("contracts.id", ondelete="CASCADE"),
        index=True,
    )

    # Which backend owns this envelope. Captured at create time from
    # settings.signing_provider so a later config switch doesn't strand
    # in-flight envelopes on the wrong provider.
    provider: Mapped[str] = mapped_column(String(40), nullable=False, default="manual")
    status: Mapped[SignatureStatus] = mapped_column(
        Enum(SignatureStatus), default=SignatureStatus.drafted, nullable=False
    )

    signer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    signer_email: Mapped[str] = mapped_column(String(255), nullable=False)
    # Optional cover note shown to the signer.
    message: Mapped[str | None] = mapped_column(Text)

    # Provider-side envelope id (Skribble/Scrive). NULL for the manual
    # provider, which is driven entirely by `sign_token`.
    external_id: Mapped[str | None] = mapped_column(String(255), index=True)
    # Opaque bearer token for the manual signing link — the token IS the
    # credential (like an org-invite token), so the signer reaches the sign
    # endpoint without an account. Unique; minted on send.
    sign_token: Mapped[str | None] = mapped_column(String(64))

    # The source document presented for signing (the quote PDF). SET NULL on
    # attachment delete — the request stays as an audit record.
    document_attachment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("file_attachments.id", ondelete="SET NULL")
    )
    # S3 key of the signed artifact + provider audit trail, set on completion
    # (ADR-016: store the signed PDF / audit trail in S3).
    signed_document_key: Mapped[str | None] = mapped_column(String(500))

    # Signing-event audit trail (the legal record for the manual provider).
    signed_ip: Mapped[str | None] = mapped_column(String(64))
    signed_user_agent: Mapped[str | None] = mapped_column(String(400))
    decline_reason: Mapped[str | None] = mapped_column(Text)

    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    declined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Task(SoftDeleteMixin, Base):
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus), default=TaskStatus.todo, nullable=False
    )
    priority: Mapped[TaskPriority] = mapped_column(
        Enum(TaskPriority), default=TaskPriority.medium, nullable=False
    )
    due_date: Mapped[date | None] = mapped_column(Date)

    assignee_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    assignee: Mapped[User | None] = relationship(back_populates="tasks", foreign_keys=[assignee_id])

    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL")
    )
    deal_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("deals.id", ondelete="SET NULL"))
    lead_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("leads.id", ondelete="SET NULL"))

    # Optimistic locking — see Deal.version. Bumped on every PATCH;
    # clients echo it as `If-Match`. Header optional in v1.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Notification(Base):
    """In-app notification for a single user.

    Distinct from `Activity` (entity timeline, visible to anyone in
    the org) and `AuditLog` (admin compliance ledger): a notification
    is something one specific person is supposed to ACT on — a task
    they were just assigned, a deal that moved in their pipeline.
    Renders in the header bell + unread counter.

    `type` is a curated slug (see `app.notifications.NotificationType`)
    so the UI can map to an icon + i18n label without parsing
    free-form text. `link_url` is the in-app target the bell links
    to ("go to the task that was just assigned"). `read_at` is null
    until the user opens / dismisses the entry.

    Not soft-deletable — notifications are an ephemeral inbox, not
    a record. A future retention cron prunes anything > 90 days
    (P3 follow-up).
    """

    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Optional actor — the user whose action triggered this
    # notification. Lets the UI render "Alice assigned you a task"
    # instead of an anonymous "task assigned".
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    type: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    # Relative path (e.g. `/leads/<uuid>`) the bell can link to. Not
    # absolute so locale prefix is added client-side.
    link_url: Mapped[str | None] = mapped_column(String(500))
    metadata_json: Mapped[str | None] = mapped_column(Text)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PipelineKind(str, enum.Enum):
    """A pipeline is either a LEAD pipeline (qualification funnel) or a
    DEAL pipeline (sales funnel). They have different semantics + render
    in different views; keeping them as separate kinds lets one org
    have multiple of each (Inbound vs Outbound leads, Enterprise vs
    SMB deals)."""

    lead = "lead"
    deal = "deal"


class Pipeline(SoftDeleteMixin, Base):
    """Customer-defined funnel. Replaces the hardcoded LeadStage /
    DealStage enums (which are kept as a denormalised cache during
    the multi-phase migration — see ADR / skills.md).

    `is_default` exists so each org has exactly one default pipeline
    per kind — that's where `Lead.create` lands by default, where the
    kanban opens on first visit, etc. Enforced application-side
    (one-of-N within the same kind via the endpoint that toggles it);
    the DB-level guarantee would need a partial unique index that
    Phase 2 will add once we trust the data shape.
    """

    __tablename__ = "pipelines"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind: Mapped[PipelineKind] = mapped_column(Enum(PipelineKind), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    stages: Mapped[list["PipelineStage"]] = relationship(
        back_populates="pipeline",
        cascade="all, delete-orphan",
        order_by="PipelineStage.position",
    )


class PipelineStage(SoftDeleteMixin, Base):
    """One column on a Pipeline's kanban. `position` is the sort
    order (small int = leftmost). `probability` is the % chance a
    deal at this stage closes won — used by the forecast widget.

    `is_won` / `is_lost` flag the terminal stages: when a deal lands
    in an `is_won` stage we treat it as realised revenue; in
    `is_lost` we treat it as discarded. Multiple won/lost stages
    per pipeline are allowed (some teams want "Won — direct" vs
    "Won — referral" for attribution).
    """

    __tablename__ = "pipeline_stages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pipeline_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("pipelines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    probability: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    is_won: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_lost: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    pipeline: Mapped[Pipeline] = relationship(back_populates="stages")


class Team(SoftDeleteMixin, Base):
    """A group of users inside an Organization — e.g. "Inbound EU",
    "Enterprise NA", "Renewals". Optional grouping (orgs work fine
    without any teams); when set, enables team-scoped list filters
    on Lead/Deal and the future round-robin assignment helper.

    Per-org slug unique (partial unique index in migration so soft-
    deleted teams free the slug). Soft-deletable so re-creating a
    team with the same name doesn't lose the historical reference
    from leads/deals that pointed at it (`team_id` on those rows
    is `SET NULL` on hard-delete via the FK; soft-delete keeps the
    relationship visible in audit-style reads).
    """

    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # URL-safe slug for future /teams/{slug} routing; unique per org
    # via the partial index in the migration (NOT a column UNIQUE
    # because we want soft-deleted rows to free the slug).
    slug: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class FileAttachment(SoftDeleteMixin, Base):
    """File attached to a Lead / Customer / Deal — uploaded contract,
    deck, scanned form, etc. The blob lives in S3 (or any S3-compatible
    store; MinIO in dev); this row is the metadata index.

    Polymorphic by `(entity_type, entity_id)` like Activity and Note.
    Soft-delete on the row; the S3 object is HARD-deleted on user
    delete to free storage immediately (restoring a soft-deleted
    attachment would require re-uploading the file — accepted
    trade-off vs. paying for orphaned blob storage indefinitely).

    Hashing: `sha256` lets us detect duplicates (same file uploaded
    twice → same hash) and verify integrity on download. Optional
    in v1 (computed at upload time; never re-verified yet).
    """

    __tablename__ = "file_attachments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # `uploader_user_id` SET NULL on user delete — the audit trail
    # is the source of truth for "who did what"; the attachment
    # itself stays attached to the entity even if the uploader leaves.
    uploader_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Original filename as the user uploaded it — preserved verbatim
    # so the download Content-Disposition can re-use it.
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    # S3 object key — see `app.storage.object_key` for the layout.
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Note(SoftDeleteMixin, Base):
    """Free-form markdown note attached to a Lead / Customer / Deal.

    Distinct from the `notes` text field on Lead/Customer — that was
    a single shared scratchpad; this is a per-user, multi-entry log
    where every team member can drop observations. Renders in the
    detail page's NotesPanel; creating one also emits a
    `note_added` Activity so the timeline reflects it.

    Polymorphic by (entity_type, entity_id) so a future Quote /
    Contract / Project can take notes too without a schema change.
    Soft-deletable (inherits `SoftDeleteMixin`) so the trash bin
    covers them like every other tenant entity.
    """

    __tablename__ = "notes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # `author_user_id` is the user who wrote the note. Nullable in
    # principle (CASCADE SET NULL on user delete) but we never insert
    # NULL — the endpoint always sets it from `get_current_user`.
    author_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Markdown source — rendering is the frontend's job. Length cap
    # is generous; CRM notes occasionally include longer meeting
    # transcripts. 16kB matches what most modern textareas handle
    # before they start visibly lagging.
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Activity(Base):
    """User-facing event timeline: "what happened to THIS lead /
    customer / deal, in human terms".

    Distinct from `AuditLog`:
      * `AuditLog` is the SECURITY ledger (compliance, forensics,
        admin-only). It records every mutation including system
        events with no user-friendly mapping.
      * `Activity` is the USER-FACING ledger rendered on the entity
        detail page. Curated: only the events a sales rep cares
        about (created, stage_change, score, note_added, …) and
        always tagged with a user-friendly `type` from the enum
        below.

    Polymorphic by `entity_type + entity_id` (Lead | Customer | Deal)
    so a future Quote / Contract entity can join the timeline
    without a schema change. Append-only — never updated, never
    soft-deleted; if the underlying entity is purged, CASCADE on
    the lead/customer/deal FKs handles cleanup via the indirect
    path (we store entity_id as plain UUID, no DB-level FK because
    polymorphic, so we rely on the `purge_orphans` follow-up).
    """

    __tablename__ = "activities"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # `actor_user_id` is nullable: system-emitted activities (an
    # incoming-email auto-import, a scheduled re-score) have no user.
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Free-form type slug — the enum lives in the API layer
    # (`app.activities.ActivityType`) so adding a new type doesn't
    # need a DB migration. UI maps the slug → translated label.
    type: Mapped[str] = mapped_column(String(40), nullable=False)
    # Optional human-readable summary ("Stage moved from new →
    # qualified"). Localised on render — see frontend.
    content: Mapped[str | None] = mapped_column(Text)
    # Structured payload for type-specific fields (old/new stage,
    # AI score number, etc). JSON serialised to keep schema flexible.
    metadata_json: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    # Plain INSERT, never INSERT...RETURNING: Postgres re-checks a RETURNING
    # row against the table's SELECT policy, and the strict audit policy
    # (migration 9f8e7d6c5b4a) makes org-scoped rows invisible to unscoped
    # sessions (register, login, org switch, Stripe webhooks) — their own
    # audit insert would fail. The id is client-generated and record_audit
    # never reads the row back, so RETURNING buys nothing here.
    __table_args__ = ({"implicit_returning": False},)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Nullable: platform-level events (a user logging in before they've
    # picked an org, webhook idempotency reconciliation) have no org
    # context. Tenant-scoped audits MUST set this.
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        index=True,
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(80))
    metadata_json: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StripeEvent(Base):
    """Idempotency log for Stripe webhook events.

    Stripe re-delivers events on retry. We must dedupe by event id to avoid
    crediting a subscription twice or rolling back a cancellation.
    """

    __tablename__ = "stripe_events"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)  # Stripe event id
    type: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payload: Mapped[str] = mapped_column(Text, nullable=False)


class WebhookEndpoint(Base):
    """One subscriber's HTTP receiver for outbox events. Per-org.

    Each endpoint subscribes to a (curated) list of `EventType` slugs
    via `enabled_events` (or the wildcard `["*"]` meaning "every
    event"). The outbox dispatcher's webhook handler looks up the
    matching endpoints for an event's org + event_type, then enqueues
    one `deliver_webhook` arq job per (endpoint, event) pair. Per-
    delivery retry is then arq's job, isolated from the outbox drain
    so a slow receiver can't back-pressure the foundation.

    `secret` is hex 64 (32 bytes random), shown ONCE on create and
    never round-tripped on subsequent reads (mirrors how Stripe /
    GitHub render webhook signing secrets). Used by `app.webhook_sign`
    to compute the `X-CRM-Signature: t=<ts>,v1=<hex>` header.

    `consecutive_failures` auto-increments per failed delivery and
    resets on success. When it crosses `WEBHOOK_AUTO_PAUSE_THRESHOLD`
    (10), `paused_at` is set automatically — admin has to manually
    unpause via PATCH so a broken endpoint doesn't keep burning
    retries forever. `last_success_at` / `last_failure_at` surface
    in the admin UI for triage.

    Not soft-deletable: deleting an endpoint is a permanent op the
    admin chose intentionally. The CASCADE on org delete keeps things
    tidy when a tenant goes away.
    """

    __tablename__ = "webhook_endpoints"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    secret: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))
    # JSON-encoded array of event_type strings. `["*"]` = subscribe
    # to every event. Kept as text not Postgres ARRAY so the schema
    # stays portable (sqlite for unit tests, etc).
    enabled_events: Mapped[str] = mapped_column(Text, nullable=False, default='["*"]')
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consecutive_failures: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_failure_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WebhookDelivery(Base):
    """One attempt to deliver one event to one endpoint.

    Cardinality: N (events) x M (matching endpoints) x P (retries).
    Useful for: "did my webhook fire for that lead?" triage in the
    admin UI, audit of what we tried to send, p95 latency tracking
    of receivers.

    `response_body_excerpt` is capped at 2 KB — the receiver's body
    might be huge (HTML error pages) and we don't want to balloon
    the DB. `latency_ms` is the wall time of the HTTP round trip,
    NOT including retry waits.

    Not RLS'd (same reasoning as outbox_events — the worker drains
    cross-org); admin endpoint filters by `organization_id` of the
    parent WebhookEndpoint via JOIN.
    """

    __tablename__ = "webhook_deliveries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    endpoint_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("webhook_endpoints.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Soft pointer (no FK): outbox rows can be pruned before their
    # deliveries; we still want the delivery row to survive for
    # historical triage.
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False)
    # "pending" while the arq job is queued, "success" / "failed" once it ran.
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    response_code: Mapped[int | None] = mapped_column(Integer)
    response_body_excerpt: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    scheduled_for: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class OutboxEvent(Base):
    """Transactional outbox (ADR-007). Domain mutations append a row
    here in the same DB transaction as the mutation. A periodic
    worker job (`drain_outbox`) claims unprocessed rows with
    `FOR UPDATE SKIP LOCKED`, invokes the in-process subscriber
    registry, and marks them processed. Guarantees at-least-once
    delivery without distributed-transaction pain.

    Not RLS'd on purpose: the worker (`crm_app` role,
    NOSUPERUSER/NOBYPASSRLS) needs to drain across all tenants in
    one pass; admin-facing reads filter by `organization_id`
    explicitly in the endpoint. `organization_id` is nullable so
    platform-level events (auth, billing webhook fan-out) can use
    the same channel.
    """

    __tablename__ = "outbox_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    payload: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_error: Mapped[str | None] = mapped_column(Text)


class ApiKey(Base):
    """A server-to-server credential for the Public API (/api/v1).

    The browser auth model (cookie + CSRF) can't serve a backend
    integrator — there's no browser to hold the cookie and no origin to
    scope CSRF to. An API key is the bearer credential for that path:
    issued by an org admin, presented as `Authorization: Bearer <token>`.

    **At-rest:** only the sha256 of the full token is stored
    (`hashed_key`, unique). The plaintext is shown exactly ONCE on
    create and never round-tripped on reads — mirrors how Stripe/GitHub
    render secrets, and how `WebhookEndpoint.secret` already behaves.
    `display_prefix` (e.g. `crmk_a1b2…wxyz`) is the non-secret label the
    UI lists so an admin can tell keys apart and pick which to revoke.

    **Token shape:** `crmk_{org_hex}_{secret}`. The org id is embedded
    (it is NOT a secret) so the bearer path can recover the tenant,
    set the `app.current_org_id` GUC, and *then* look the key up under
    RLS — the same trick the e-signature `sign_token` uses to read an
    RLS'd row before any session exists.

    **Scopes:** a JSON array of `ApiKeyScope` values (`["read"]` /
    `["read","write"]`). The bearer dependency maps the request verb to
    the scope it needs (GET→read, mutating→write).

    **Revocation is soft** (`revoked_at` timestamp, not a row delete) so
    the audit trail of which key did what survives the revoke. `expires_at`
    is an optional hard cutoff. A key is only usable while
    `revoked_at IS NULL AND (expires_at IS NULL OR expires_at > now())`
    AND its creator user is still active (deactivating a user kills their
    keys — a deliberate v1 coupling so there's no orphaned credential
    outliving the human who owns it).

    Org-scoped + RLS like every tenant table. NOT soft-deletable in the
    trash sense — `revoked_at` is the lifecycle end-state.
    """

    __tablename__ = "api_keys"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # sha256 hex of the full `crmk_…` token. Unique so a lookup by hash
    # resolves at most one key.
    hashed_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    # Non-secret label for the UI list, e.g. `crmk_a1b2…wxyz`.
    display_prefix: Mapped[str] = mapped_column(String(40), nullable=False)
    # JSON-encoded array of ApiKeyScope values. Text (not PG ARRAY/enum)
    # so per-resource scopes can be added later without a migration.
    scopes: Mapped[str] = mapped_column(Text, nullable=False, default='["read"]')
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WebForm(Base):
    """A public Web-to-Lead capture form.

    An org admin mints a form; its `token` ships inside an embed snippet on
    the customer's own website. A visitor's submission hits the public,
    unauthenticated `POST /api/public/forms/{token}/submit`, which creates a
    Lead in this form's org.

    **Token (`crmf_{org_hex}_{secret}`)** is a PUBLIC identifier, not a
    secret — it sits in the page HTML. The embedded org lets the public path
    set the RLS GUC and look the form up under row-level security before any
    session exists (see `app.web_forms`). Stored plaintext + unique so a
    presented token resolves with one indexed seek.

    Not soft-deletable: an `active` toggle pauses capture without deleting
    the embed, and removal is a hard DELETE. Org-scoped + RLS like every
    tenant table.
    """

    __tablename__ = "web_forms"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # Public `crmf_…` identifier embedded in the snippet. Plaintext + unique.
    token: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    # Stamped onto every Lead this form creates (e.g. "Website", "Ads").
    default_source: Mapped[str | None] = mapped_column(String(120))
    # Where to send the browser after a successful HTML-form post. When set,
    # the public endpoint replies 303 → here; otherwise a default thank-you.
    redirect_url: Mapped[str | None] = mapped_column(String(500))
    # Paused forms reject submissions with 404 (indistinguishable from a
    # bad token, so a paused form leaks nothing).
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Denormalised lifetime counter for the UI; bumped on each accepted post.
    submission_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class SalesGoal(Base):
    """A sales target for a period, scoped to a rep, a team, or the whole org.

    Scope is determined by which FK is set: `owner_id` → a single rep's
    target; `team_id` → a team's target; both null → an org-wide target.
    Attainment is computed at read time by the performance endpoint against
    closed-won deals (EUR-normalised), never stored.

    Org-scoped + RLS like every tenant table. Not soft-deletable — a stale
    goal is hard-DELETEd.
    """

    __tablename__ = "sales_goals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Null owner_id + null team_id = org-wide goal; owner_id set = per-rep;
    # team_id set = per-team. The endpoint treats owner_id as the more
    # specific scope when both are present.
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    team_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teams.id", ondelete="SET NULL")
    )
    period: Mapped[GoalPeriod] = mapped_column(Enum(GoalPeriod), nullable=False)
    # First day of the goal window (e.g. 2026-06-01 for June, Q3, or 2026).
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    metric: Mapped[GoalMetric] = mapped_column(Enum(GoalMetric), nullable=False)
    # Target in EUR (revenue) or whole deals (deal_count). Numeric for both.
    target: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AutomationRule(Base):
    """A no-/low-code "when X, do Y" rule, per-org (ADR-007 built on the
    outbox event bus).

    `trigger` selects the firing condition (`AutomationTrigger`); `action`
    selects the effect (`AutomationAction`). `action_config` is a JSON blob
    whose shape depends on the action — kept as text (not Postgres JSON) so
    the schema stays portable, mirroring `WebhookEndpoint.enabled_events`:
      * create_task: {title, description?, due_in_days?, priority?,
                      assignee: "owner"|"none"}
      * send_notification: {title, body?}
      * change_stage: {to_stage}  (deal triggers only)

    For the time-based `lead_stale` trigger, `stale_days` lives in
    `action_config` too (the threshold the cron compares `Lead.updated_at`
    against). `enabled` gates evaluation. `run_count` / `last_run_at` are
    denormalised health counters surfaced in the admin UI.

    Org-scoped + RLS like every tenant table. Config object, not a record —
    hard-DELETEd, no soft-delete (same call as WebhookEndpoint).
    """

    __tablename__ = "automation_rules"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    trigger: Mapped[AutomationTrigger] = mapped_column(Enum(AutomationTrigger), nullable=False)
    action: Mapped[AutomationAction] = mapped_column(Enum(AutomationAction), nullable=False)
    # JSON-encoded action parameters. Text not JSON for sqlite-test parity.
    action_config: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    run_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AutomationRun(Base):
    """One execution attempt of one rule against one entity — the audit
    trail + the idempotency ledger.

    `idempotency_key` is the dedupe primitive: an event-driven run keys on
    `{rule_id}:{event_id}` (so an outbox row retried by the drain doesn't
    double-fire the action); a stale-scan run keys on
    `{rule_id}:{lead_id}:{YYYY-MM-DD}` (so the cron fires at most once per
    lead per day). A row is inserted in the SAME transaction as the action;
    a UNIQUE violation on the key means "already ran" → skip. `status` is
    success / failed / skipped; `detail` carries the human summary or the
    error string for triage.

    NOT RLS'd — same reasoning as `webhook_deliveries` / `outbox_events`:
    the worker writes these cross-org and the admin endpoint filters by the
    parent rule's `organization_id`. We still store `organization_id`
    denormalised for that filter + cheap analytics.
    """

    __tablename__ = "automation_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("automation_rules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_type: Mapped[str | None] = mapped_column(String(40))
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---- WhatsApp Business Cloud API (omnichannel inbox, phase 1) ----
class WhatsAppAccountStatus(str, enum.Enum):
    active = "active"
    disabled = "disabled"


class ConversationChannel(str, enum.Enum):
    """Messaging channel a conversation rides. Only `whatsapp` is wired in
    phase 1; `instagram` / `messenger` are declared ahead of their adapters
    (same Meta Graph + webhook layer) so the schema doesn't churn later."""

    whatsapp = "whatsapp"
    instagram = "instagram"
    messenger = "messenger"


class ConversationStatus(str, enum.Enum):
    open = "open"
    closed = "closed"
    # Filed away by an agent — hidden from the default inbox and, unlike a
    # `closed` thread, NOT auto-reopened when the contact messages again.
    archived = "archived"


class MessageDirection(str, enum.Enum):
    inbound = "inbound"
    outbound = "outbound"


class MessageType(str, enum.Enum):
    text = "text"
    image = "image"
    document = "document"
    audio = "audio"
    video = "video"
    sticker = "sticker"
    location = "location"
    contacts = "contacts"
    # Both directions: the quick-reply buttons / list menus we send, and the
    # button_reply/list_reply the contact taps back (stored with the tapped
    # title as the body so the thread stays readable).
    interactive = "interactive"
    # Both directions: an emoji reaction to another message. The emoji is the
    # body; `context_wa_message_id` points at the message reacted to. An empty
    # body means the reaction was removed.
    reaction = "reaction"
    # Outbound only: a pre-approved WhatsApp message template (business-initiated
    # send outside the 24h window). Inbound never carries this type.
    template = "template"
    # Anything we don't model yet (reactions, system notifications) lands here so
    # an unexpected payload is persisted, not dropped or crashed on.
    unsupported = "unsupported"


class MessageStatus(str, enum.Enum):
    """Lifecycle. Inbound messages are born `received`. Outbound messages
    walk pending → sent → delivered → read (driven by Meta status webhooks),
    or → failed."""

    received = "received"
    pending = "pending"
    sent = "sent"
    delivered = "delivered"
    read = "read"
    failed = "failed"


class WhatsAppAccount(Base):
    """A tenant's connected WhatsApp Business number (Cloud API).

    **Deliberately NOT RLS'd — it is a routing root, like `organizations`.**
    Inbound Meta webhooks arrive UNauthenticated and identify the tenant only
    by the `phone_number_id` in the payload; the receiver must resolve that to
    an org BEFORE any tenant context exists, so this lookup can't sit behind a
    row-level-security GUC (the runtime role is NOBYPASSRLS). Isolation for the
    authenticated API surface is enforced in the app layer (every query filters
    `organization_id`), and the sensitive `access_token` is encrypted at rest —
    so a non-RLS table here leaks nothing a DB dump wouldn't, while keeping the
    webhook routable. `phone_number_id` is globally UNIQUE: one number ↔ one org.
    """

    __tablename__ = "whatsapp_accounts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Meta's stable id for the WhatsApp phone number. The routing key for
    # inbound webhooks — globally unique so a payload maps to exactly one org.
    phone_number_id: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    # WhatsApp Business Account id (the parent of the phone number). Optional —
    # only used for display / future template management.
    waba_id: Mapped[str | None] = mapped_column(String(64))
    # Human-readable "+49 151 ..." and the Meta-verified business name, both
    # echoed from Meta on connect for the settings UI.
    display_phone_number: Mapped[str | None] = mapped_column(String(32))
    verified_name: Mapped[str | None] = mapped_column(String(255))
    # Permanent (system-user) access token for Graph API sends. Encrypted at
    # rest (Fernet) — a DB dump can't send messages as this tenant. Width holds
    # the Fernet token of a long Meta token (~200 chars plaintext → ~360 enc).
    access_token: Mapped[str] = mapped_column(EncryptedSecret(1024), nullable=False)
    status: Mapped[WhatsAppAccountStatus] = mapped_column(
        Enum(WhatsAppAccountStatus),
        default=WhatsAppAccountStatus.active,
        server_default=WhatsAppAccountStatus.active.value,
        nullable=False,
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Conversation(Base):
    """A thread with one external contact on one connected channel.

    Org-scoped + RLS like every tenant table. Polymorphically linkable to a
    Lead and/or a Customer (both optional) so an inbox thread can be attached
    to the CRM record it belongs to without forcing a link up front. Uniqueness
    is `(organization_id, account_id, contact_wa_id)` — one open thread per
    (connected number, contact)."""

    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("whatsapp_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    channel: Mapped[ConversationChannel] = mapped_column(
        Enum(ConversationChannel),
        default=ConversationChannel.whatsapp,
        server_default=ConversationChannel.whatsapp.value,
        nullable=False,
    )
    # The contact's WhatsApp id (their phone in E.164 digits, no +). Meta calls
    # this `wa_id`. The thread key together with account_id.
    contact_wa_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    # Profile name Meta attaches to inbound messages (best-effort, user-set).
    contact_name: Mapped[str | None] = mapped_column(String(255))
    lead_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("leads.id", ondelete="SET NULL")
    )
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL")
    )
    status: Mapped[ConversationStatus] = mapped_column(
        Enum(ConversationStatus),
        default=ConversationStatus.open,
        server_default=ConversationStatus.open.value,
        nullable=False,
    )
    # Denormalised for the inbox list view (avoid a per-row subquery).
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    last_message_preview: Mapped[str | None] = mapped_column(String(255))
    unread_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Anchor for WhatsApp's 24h customer-service window: timestamp of the most
    # recent INBOUND message. Free-form (non-template) sends are only allowed
    # while now < last_inbound_at + 24h; None = the contact has never messaged.
    last_inbound_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    # Team-inbox ownership: the agent responsible for this thread. NULL = in the
    # shared unassigned queue. SET NULL on user delete so a departing agent's
    # threads fall back to the queue instead of cascading away.
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan"
    )


class Message(Base):
    """One message in a Conversation, inbound or outbound.

    Org-scoped + RLS. `wa_message_id` is Meta's `wamid` — UNIQUE (nullable, so
    multiple in-flight outbound rows can coexist before they get an id) so a
    replayed inbound webhook or a duplicated status callback can't create two
    rows for the same message."""

    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Meta's `wamid`. UNIQUE for idempotency; nullable because an outbound row
    # exists (status=pending) before the Graph send returns its id.
    wa_message_id: Mapped[str | None] = mapped_column(String(128), unique=True, index=True)
    direction: Mapped[MessageDirection] = mapped_column(Enum(MessageDirection), nullable=False)
    type: Mapped[MessageType] = mapped_column(
        Enum(MessageType),
        default=MessageType.text,
        server_default=MessageType.text.value,
        nullable=False,
    )
    # Text body or media caption. Null for a bare media/location message.
    body: Mapped[str | None] = mapped_column(Text)
    # Meta media id (download via Graph later) + an external/public url (e.g. an
    # outbound send-by-link source).
    media_id: Mapped[str | None] = mapped_column(String(128))
    media_url: Mapped[str | None] = mapped_column(String(1024))
    # S3 object key once an INBOUND media message is mirrored off Meta's short-
    # lived CDN into our own bucket. Null until the `mirror_whatsapp_media`
    # worker job lands; served to the agent via a presigned download URL.
    media_storage_key: Mapped[str | None] = mapped_column(String(512))
    # The wamid of the message this one reacts to / quotes (Meta's
    # reaction.message_id or context.id). Indexed so the UI can attach a
    # reaction to its target bubble.
    context_wa_message_id: Mapped[str | None] = mapped_column(String(128), index=True)
    status: Mapped[MessageStatus] = mapped_column(Enum(MessageStatus), nullable=False)
    # Failure reason for an outbound send (Graph API error).
    error: Mapped[str | None] = mapped_column(Text)
    # The agent who sent an outbound message (null for inbound / system).
    sender_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    # Message time: Meta's timestamp for inbound, send time for outbound.
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class FxRate(Base):
    """Reference FX rates, EUR-based (1 EUR = ``rate`` units of ``quote``).

    Global, NOT tenant-scoped — a rate is identical for every org, so no
    RLS and no ``organization_id`` (same posture as ``outbox_events`` /
    ``webhook_deliveries``). Refreshed daily by the ``refresh_fx_rates``
    worker cron from the ECB feed (frankfurter.app). One row per quote
    currency; the worker UPSERTs in place and stamps ``as_of`` (the ECB
    publication date) so the dashboard can honestly say "converted at ECB
    rates as of <date>" instead of shipping silent, stale fake FX.

    Convention matches the ECB / frankfurter feed: ``rate`` = how many
    units of ``quote`` you get for 1 EUR (e.g. EUR→USD ≈ 1.08). To turn an
    amount in ``quote`` into EUR, divide by ``rate``.
    """

    __tablename__ = "fx_rates"

    base: Mapped[str] = mapped_column(String(3), primary_key=True, default="EUR")
    quote: Mapped[str] = mapped_column(String(3), primary_key=True)
    rate: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    as_of: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="frankfurter")
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class LlmUsage(Base):
    """One LLM call's token usage, attributed to an org (and user when the
    call came from a request, not a background job).

    Cost/observability for a paid AI product: "how much is each org spending
    on AI, by use case?" Written best-effort right after a successful
    completion via `app.services.llm.capture_usage` + `llm_usage.persist_usage`
    — streaming calls don't carry usage from the providers, so only the
    blocking call sites (lead scoring, customer summary, assistant chat) record.

    Tenant-scoped + RLS'd (ENABLE+FORCE+`tenant_isolation`) like every other
    org table; the request/worker GUC scopes reads and writes.
    """

    __tablename__ = "llm_usage"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Null for background jobs (e.g. the worker re-scoring a lead) — no HTTP user.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    # Coarse bucket: "lead_scoring" | "customer_summary" | "assistant" | ...
    use_case: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
