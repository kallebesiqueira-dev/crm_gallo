# Drawings of the henhouse

The UML of Gallo CRM, drawn from the code: `backend/app/models.py`, the routers, the worker,
`docker-compose.yml` and `frontend/src`. GitHub draws the diagrams by itself. In VS Code the
extension *Markdown Preview Mermaid Support* does the same.

Reading marks: `«FK»` is a foreign key, `«poly»` a pointer without one, `«computed»` a property that
has no column. In the table maps, `||` is exactly one, `|o` zero or one, `o{` zero or many.

Change a table, a flow or a container, and the drawing changes in the same pull request.

[Back to the README](../README.md)

## Contents

1. [Who belongs where: identity and tenancy](#1-who-belongs-where-identity-and-tenancy)
2. [The core: leads, customers, deals, tasks](#2-the-core-leads-customers-deals-tasks)
3. [Around a record: notes, files, history](#3-around-a-record-notes-files-history)
4. [The plumbing: events, webhooks, audit](#4-the-plumbing-events-webhooks-audit)
5. [Quotes, contracts, products](#5-quotes-contracts-products)
6. [WhatsApp, keys, forms, automations](#6-whatsapp-keys-forms-automations)
7. [Companies, custom fields, tags, imports, goals](#7-companies-custom-fields-tags-imports-goals)
8. [Every value a field can have](#8-every-value-a-field-can-have)
9. [The table map](#9-the-table-map)
10. [The fence: which tables the database guards](#10-the-fence-which-tables-the-database-guards)
11. [Components](#11-components)
12. [Containers (docker compose)](#12-containers-docker-compose)
13. [Who can do what](#13-who-can-do-what)
14. [Sequence: signing in, and a stolen token](#14-sequence-signing-in-and-a-stolen-token)
15. [Sequence: scoring a lead](#15-sequence-scoring-a-lead)
16. [Sequence: an event leaves the building](#16-sequence-an-event-leaves-the-building)
17. [Sequence: paying](#17-sequence-paying)
18. [States: deal, quote, contract, signature, webhook](#18-states-deal-quote-contract-signature-webhook)
19. [With a worker, and without one](#19-with-a-worker-and-without-one)
20. [The demo: one click, one company](#20-the-demo-one-click-one-company)
21. [The rooster: what he reads, what he says](#21-the-rooster-what-he-reads-what-he-says)
22. [The front end](#22-the-front-end)

---

## 1. Who belongs where: identity and tenancy

```mermaid
classDiagram
    class Organization {
        +UUID id
        +str name
        +str slug
        +Plan plan
        +BillingCycle billing_cycle
        +datetime plan_started_at
        +datetime plan_renewed_at
        +datetime plan_canceled_at
        +datetime trial_ends_at
        +str stripe_customer_id
        +str stripe_subscription_id
        +int retention_months
        +Currency default_currency
        +datetime created_at
        +datetime updated_at
    }
    class User {
        +UUID id
        +str email
        +str full_name
        +str hashed_password
        +UserRole role  «legacy»
        +str locale
        +str display_currency
        +bool is_active
        +str avatar_key
        +bool email_verified
        +bool mfa_enabled
        +str mfa_secret
        +datetime mfa_enrolled_at
        +UUID last_active_org_id  «FK»
        +UUID team_id  «FK»
        +bool is_demo  «computed»
        +datetime created_at
        +datetime updated_at
    }
    class OrgMembership {
        +UUID user_id  «PK,FK»
        +UUID organization_id  «PK,FK»
        +UserRole role
        +datetime created_at
    }
    class OrgInvite {
        +UUID id
        +UUID organization_id  «FK»
        +str email
        +UserRole role
        +str token  «unique»
        +datetime expires_at
        +UUID created_by_user_id  «FK»
        +datetime accepted_at
        +datetime created_at
    }
    class PasswordResetToken {
        +UUID id
        +UUID user_id  «FK»
        +str token  «unique»
        +datetime expires_at
        +datetime used_at
        +datetime created_at
    }
    class EmailVerificationToken {
        +UUID id
        +UUID user_id  «FK»
        +str token  «unique»
        +datetime expires_at
        +datetime used_at
        +datetime created_at
    }
    class MfaBackupCode {
        +UUID id
        +UUID user_id  «FK»
        +str code_hash
        +datetime used_at
        +datetime created_at
    }
    class Team {
        +UUID id
        +UUID organization_id  «FK»
        +str name
        +str slug
        +datetime deleted_at
        +datetime created_at
        +datetime updated_at
    }

    Organization "1" *-- "0..*" OrgMembership : has
    User "1" *-- "0..*" OrgMembership : has
    Organization "1" --> "0..*" OrgInvite : invites
    User "0..1" --> "0..*" OrgInvite : created
    User "1" --> "0..*" PasswordResetToken : requests
    User "1" --> "0..*" EmailVerificationToken : confirms
    User "1" --> "0..*" MfaBackupCode : owns
    Organization "1" --> "0..*" Team : groups
    Team "0..1" --> "0..*" User : members
    Organization "0..1" <-- "0..*" User : last_active_org
```

`OrgMembership` holds the role, so one person can be `admin` in one company and `sales_agent` in
another. `User.role` is left over from the single-company days; permissions read the membership.
Everyone who signs up gets a company of their own and is its admin. Colleagues arrive by invitation.

`User.is_demo` is computed from the address of the account. It is true for a visitor of the
one-click demo ([chapter 20](#20-the-demo-one-click-one-company)).

---

## 2. The core: leads, customers, deals, tasks

```mermaid
classDiagram
    class Lead {
        +UUID id
        +UUID organization_id  «FK»
        +str first_name
        +str last_name
        +str email
        +str phone
        +str company
        +str industry
        +str country
        +int company_size
        +float budget
        +str source
        +str notes
        +LeadStage stage
        +UUID team_id  «FK»
        +int ai_score
        +str ai_priority
        +str ai_next_action
        +float ai_conversion_probability
        +str ai_risk_analysis
        +datetime ai_scored_at
        +UUID company_id  «FK»
        +dict custom_fields
        +datetime contact_consent_at
        +str consent_source
        +int version  «optimistic lock»
        +UUID owner_id  «FK»
        +datetime created_at
        +datetime updated_at
    }
    class Customer {
        +UUID id
        +UUID organization_id  «FK»
        +str first_name
        +str last_name
        +str email
        +str phone
        +str company
        +str industry
        +str country
        +str address
        +str website
        +str notes
        +str avatar_key
        +str ai_summary
        +datetime ai_summary_updated_at
        +UUID company_id  «FK»
        +dict custom_fields
        +datetime contact_consent_at
        +str consent_source
        +int version  «optimistic lock»
        +UUID owner_id  «FK»
        +datetime created_at
        +datetime updated_at
    }
    class Deal {
        +UUID id
        +UUID organization_id  «FK»
        +str title
        +float value
        +Currency currency
        +DealStage stage
        +int probability
        +date expected_close_date
        +str notes
        +UUID company_id  «FK»
        +dict custom_fields
        +NextActionType next_action_type
        +datetime next_action_at
        +UUID team_id  «FK»
        +int sort_index
        +int version  «optimistic lock»
        +UUID customer_id  «FK»
        +UUID owner_id  «FK»
        +datetime created_at
        +datetime updated_at
    }
    class Task {
        +UUID id
        +UUID organization_id  «FK»
        +str title
        +str description
        +TaskStatus status
        +TaskPriority priority
        +date due_date
        +UUID assignee_id  «FK»
        +UUID customer_id  «FK»
        +UUID deal_id  «FK»
        +UUID lead_id  «FK»
        +int version  «optimistic lock»
        +datetime created_at
        +datetime updated_at
    }
    class Pipeline {
        +UUID id
        +UUID organization_id  «FK»
        +PipelineKind kind
        +str name
        +str slug
        +bool is_default
        +datetime created_at
        +datetime updated_at
    }
    class PipelineStage {
        +UUID id
        +UUID pipeline_id  «FK»
        +str name
        +str slug
        +int position
        +int probability
        +bool is_won
        +bool is_lost
        +datetime created_at
        +datetime updated_at
    }


    Customer "0..1" --> "0..*" Deal : has
    Pipeline "1" *-- "1..*" PipelineStage : columns
    Customer "0..1" --> "0..*" Task : about
    Deal "0..1" --> "0..*" Task : about
    Lead "0..1" --> "0..*" Task : about
```

All six carry `deleted_at`, so deleting means moving to the trash. A `PipelineStage` finds its
company through its pipeline; the others have `organization_id` themselves.

Where there is a `version`, an edit sends the version it last read in `If-Match`. A stale one gets
`412`, a missing one `428`. The same rule covers companies and products.

`next_action_type` and `next_action_at` are the follow-up that the first screen is built on.

---

## 3. Around a record: notes, files, history

```mermaid
classDiagram
    class SoftDeleteMixin {
        <<mixin>>
        +datetime deleted_at
    }
    class Note {
        +UUID id
        +UUID organization_id  «FK»
        +UUID author_user_id  «FK»
        +str entity_type  «poly»
        +UUID entity_id  «poly»
        +str body  «markdown»
        +datetime created_at
        +datetime updated_at
    }
    class Activity {
        +UUID id
        +UUID organization_id  «FK»
        +UUID actor_user_id  «FK»
        +str entity_type  «poly»
        +UUID entity_id  «poly»
        +str type
        +str content
        +str metadata_json
        +datetime created_at
    }
    class FileAttachment {
        +UUID id
        +UUID organization_id  «FK»
        +UUID uploader_user_id  «FK»
        +str entity_type  «poly»
        +UUID entity_id  «poly»
        +str filename
        +str content_type
        +int size_bytes
        +str sha256
        +str storage_key  «S3»
        +datetime created_at
    }
    class Notification {
        +UUID id
        +UUID organization_id  «FK»
        +UUID user_id  «FK recipient»
        +UUID actor_user_id  «FK»
        +str type
        +str title
        +str body
        +str link_url
        +str metadata_json
        +datetime read_at
        +datetime created_at
    }

    SoftDeleteMixin <|-- Note
    SoftDeleteMixin <|-- FileAttachment
```

Notes, activities and files point at their record with `(entity_type, entity_id)` and no foreign
key, so a new kind of record can have them without a migration. The history (`Activity`) only grows.
A `Notification` belongs to one person.

---

## 4. The plumbing: events, webhooks, audit

```mermaid
classDiagram
    class AuditLog {
        +UUID id
        +UUID organization_id  «FK, nullable»
        +UUID actor_id  «FK»
        +str action
        +str entity_type
        +str entity_id
        +str metadata_json
        +datetime created_at
    }
    class OutboxEvent {
        +UUID id
        +UUID organization_id  «FK, nullable»
        +str event_type
        +str payload  «json»
        +datetime occurred_at
        +datetime processed_at
        +int attempt_count
        +str last_error
    }
    class WebhookEndpoint {
        +UUID id
        +UUID organization_id  «FK»
        +str url
        +str secret  «shown once»
        +str description
        +str enabled_events  «json, default star»
        +datetime paused_at
        +int consecutive_failures
        +datetime last_success_at
        +datetime last_failure_at
        +UUID created_by_user_id  «FK»
        +datetime created_at
    }
    class WebhookDelivery {
        +UUID id
        +UUID endpoint_id  «FK»
        +UUID event_id  «soft ptr»
        +str event_type
        +int attempt
        +str status
        +int response_code
        +str response_body_excerpt
        +str error
        +int latency_ms
        +datetime scheduled_for
        +datetime finished_at
    }
    class StripeEvent {
        +str id  «PK, stripe evt»
        +str type
        +datetime received_at
        +datetime processed_at
        +str payload
    }

    WebhookEndpoint "1" *-- "0..*" WebhookDelivery : attempts
```

`StripeEvent` remembers each event Stripe sent, so a repeated one changes nothing. A webhook secret
is shown once, when the endpoint is created.

---

## 5. Quotes, contracts, products

```mermaid
classDiagram
    class Product {
        +UUID id
        +UUID organization_id  «FK»
        +str name
        +str sku
        +str description
        +ProductType type
        +Decimal price
        +str currency
        +str unit
        +bool active
        +UUID owner_id  «FK»
        +int version
    }
    class Quote {
        +UUID id
        +UUID organization_id  «FK»
        +UUID deal_id  «FK»
        +UUID customer_id  «FK»
        +str number
        +int version
        +QuoteStatus status
        +str title
        +Currency currency
        +date valid_until
        +Decimal subtotal
        +Decimal tax_rate
        +Decimal tax_amount
        +Decimal total
        +str notes
        +UUID owner_id  «FK»
        +UUID superseded_by  «FK»
        +datetime sent_at
        +datetime accepted_at
        +datetime declined_at
    }
    class QuoteLineItem {
        +UUID id
        +UUID organization_id  «FK»
        +UUID quote_id  «FK»
        +str description
        +Decimal quantity
        +Decimal unit_price
        +Decimal line_total
        +int sort_index
    }
    class Contract {
        +UUID id
        +UUID organization_id  «FK»
        +UUID quote_id  «FK»
        +UUID deal_id  «FK»
        +UUID customer_id  «FK»
        +str number
        +int version
        +ContractStatus status
        +str title
        +Currency currency
        +Decimal value
        +date effective_date
        +date end_date
        +bool auto_renew
        +int renewal_term_months
        +str body
        +str notes
        +UUID owner_id  «FK»
        +UUID superseded_by  «FK»
        +UUID applied_template_id  «FK»
        +datetime sent_at
        +datetime signed_at
        +datetime activated_at
        +datetime terminated_at
    }
    class SignatureRequest {
        +UUID id
        +UUID organization_id  «FK»
        +UUID quote_id  «FK»
        +UUID contract_id  «FK»
        +str provider
        +SignatureStatus status
        +str message
        +str external_id
        +UUID owner_id  «FK»
        +str signer_name
        +str signer_email
        +str sign_token
        +UUID document_attachment_id  «FK»
        +str signed_document_key
        +datetime sent_at
        +datetime viewed_at
        +datetime signed_at
        +datetime declined_at
        +str decline_reason
        +str signed_ip
        +str signed_user_agent
    }
    class DocumentTemplate {
        +UUID id
        +UUID organization_id  «FK»
        +DocumentType doc_type
        +str name
        +str body
        +bool is_default
        +UUID created_by_user_id  «FK»
    }
    Quote "1" --> "*" QuoteLineItem : line_items
    Quote ..> Contract : "converted to"
    DocumentTemplate ..> Contract : renders
    Quote ..> SignatureRequest
    Contract ..> SignatureRequest
    Product ..> QuoteLineItem : "pre-fills"
```

A sent document is frozen. Sending it again with changes makes a new version, and the old one points
to it through `superseded_by`. Line items keep no link to the catalogue: a product fills in the line,
and a later price change does not rewrite old quotes.

---

## 6. WhatsApp, keys, forms, automations

```mermaid
classDiagram
    class WhatsAppAccount {
        +UUID id
        +UUID organization_id  «FK»
        +str phone_number_id
        +str waba_id
        +str display_phone_number
        +str verified_name
        +str access_token  «encrypted»
        +WhatsAppAccountStatus status
        +UUID created_by_user_id  «FK»
    }
    class Conversation {
        +UUID id
        +UUID organization_id  «FK»
        +UUID account_id  «FK»
        +ConversationChannel channel
        +str contact_wa_id
        +str contact_name
        +UUID lead_id  «FK»
        +UUID customer_id  «FK»
        +ConversationStatus status
        +datetime last_message_at
        +str last_message_preview
        +datetime last_inbound_at  «24 h window»
        +int unread_count
        +UUID assignee_id  «FK»
    }
    class Message {
        +UUID id
        +UUID organization_id  «FK»
        +UUID conversation_id  «FK»
        +str wa_message_id
        +MessageDirection direction
        +MessageType type
        +str body
        +str media_id
        +str media_url
        +str context_wa_message_id  «reply to»
        +str media_storage_key
        +MessageStatus status
        +str error
        +UUID sender_user_id  «FK»
        +datetime timestamp
    }
    class ApiKey {
        +UUID id
        +UUID organization_id  «FK»
        +str name
        +str hashed_key  «sha256»
        +str display_prefix
        +str scopes
        +datetime last_used_at
        +datetime expires_at
        +datetime revoked_at
        +UUID created_by_user_id  «FK»
    }
    class WebForm {
        +UUID id
        +UUID organization_id  «FK»
        +str name
        +str token
        +str default_source
        +str redirect_url
        +bool active
        +int submission_count
        +UUID created_by_user_id  «FK»
    }
    class AutomationRule {
        +UUID id
        +UUID organization_id  «FK»
        +str name
        +str description
        +bool enabled
        +AutomationTrigger trigger
        +AutomationAction action
        +str action_config  «JSON»
        +int run_count
        +datetime last_run_at
        +UUID created_by_user_id  «FK»
    }
    class AutomationRun {
        +UUID id
        +UUID rule_id  «FK»
        +UUID organization_id  «FK»
        +str idempotency_key
        +str status
        +str entity_type
        +UUID entity_id
        +str detail
    }
    WhatsAppAccount "1" --> "*" Conversation
    Conversation "1" --> "*" Message
    AutomationRule "1" --> "*" AutomationRun
```

The WhatsApp access token is encrypted at rest. `last_inbound_at` decides whether a free message may
be sent: 24 hours after the contact last wrote, only approved templates go out. A run of an
automation has a unique `idempotency_key`, so the same event cannot fire a rule twice.

---

## 7. Companies, custom fields, tags, imports, goals

```mermaid
classDiagram
    class Company {
        +UUID id
        +UUID organization_id  «FK»
        +str name
        +str industry
        +str website
        +str email
        +str phone
        +str address
        +str notes
        +str country
        +int size
        +str avatar_key
        +dict custom_fields
        +UUID owner_id  «FK»
        +int version
    }
    class SavedSegment {
        +UUID id
        +UUID organization_id  «FK»
        +str entity_type
        +str name
        +dict filters
        +UUID created_by_id  «FK»
    }
    class Tag {
        +UUID id
        +UUID organization_id  «FK»
        +str name
        +str color
    }
    class EntityTag {
        +UUID id
        +UUID organization_id  «FK»
        +UUID tag_id  «FK»
        +str entity_type
        +UUID entity_id
    }
    Tag "1" --> "*" EntityTag
```

```mermaid
classDiagram
    class CustomFieldDefinition {
        +UUID id
        +UUID organization_id  «FK»
        +str entity_type
        +str key
        +str label
        +CustomFieldType field_type
        +list options
        +bool required
        +int position
    }
    class ImportJob {
        +UUID id
        +UUID organization_id  «FK»
        +ImportEntityType entity_type
        +ImportMode mode
        +ImportStatus status
        +str filename
        +str content_type
        +str storage_key
        +int total_rows
        +int created_count
        +int updated_count
        +int skipped_count
        +int error_count
        +list error_report
        +str error_message
        +UUID created_by_user_id  «FK»
        +datetime finished_at
    }
    class SalesGoal {
        +UUID id
        +UUID organization_id  «FK»
        +UUID owner_id  «FK»
        +UUID team_id  «FK»
        +GoalPeriod period
        +date period_start
        +GoalMetric metric
        +Decimal target
    }
```

```mermaid
classDiagram
    class FxRate {
        +str base  «PK»
        +str quote  «PK»
        +Decimal rate
        +date as_of
        +str source
        +datetime fetched_at
    }
    class LlmUsage {
        +UUID id
        +UUID organization_id  «FK»
        +UUID user_id  «FK»
        +str use_case
        +str provider
        +str model
        +int input_tokens
        +int output_tokens
        +datetime created_at
    }
```

`FxRate` belongs to nobody: exchange rates are the same for every company.

---

## 8. Every value a field can have

| Group | Name | Values |
|---|---|---|
| People | `UserRole` | admin, manager, sales_agent, support_agent, client |
| Sales | `LeadStage` | new, contacted, qualified, proposal_sent, negotiation, won, lost |
| | `DealStage` | new, qualified, proposal_sent, negotiation, won, lost |
| | `NextActionType` | call, whatsapp, email, proposal, meeting, follow_up, contract, chase, other |
| | `PipelineKind` | lead, deal |
| | `Currency` | EUR, CHF, USD, GBP |
| Work | `TaskStatus` | todo, in_progress, done |
| | `TaskPriority` | low, medium, high |
| | `GoalPeriod` | month, quarter, year |
| | `GoalMetric` | revenue, deal_count |
| Paper | `QuoteStatus` | draft, sent, accepted, declined, expired |
| | `ContractStatus` | draft, sent, signed, active, terminated, expired |
| | `SignatureStatus` | drafted, sent, viewed, signed, declined, countersigned, cancelled |
| | `DocumentType` | contract |
| | `ProductType` | product, service |
| Plans | `Plan` | free, standard, business, premium |
| | `BillingCycle` | monthly, yearly |
| Doors | `ApiKeyScope` | read, write |
| | `ConversationChannel` | whatsapp (in use), instagram and messenger (reserved) |
| | `ConversationStatus` | open, closed, archived |
| | `WhatsAppAccountStatus` | active, disabled |
| | `MessageDirection` | inbound, outbound |
| | `MessageStatus` | received, pending, sent, delivered, read, failed |
| Imports | `ImportEntityType` | lead, customer |
| | `ImportMode` | create, upsert |
| | `ImportStatus` | pending, processing, completed, failed |
| Fields | `CustomFieldType` | text, textarea, number, date, boolean, select, multiselect, url, email |
| Rules | `AutomationTrigger` | lead_created, deal_created, deal_won, deal_lost, deal_stage_changed, customer_created, task_overdue, user_invited, lead_stale |
| | `AutomationAction` | create_task, send_notification, change_stage |

Events that leave through the outbox (`app/events.py`):

| About | Events |
|---|---|
| Lead | `lead.created`, `lead.stage_changed` |
| Deal | `deal.created`, `deal.stage_changed`, `deal.won`, `deal.lost` |
| Quote | `quote.created`, `quote.sent`, `quote.accepted`, `quote.declined` |
| Contract | `contract.created`, `contract.sent`, `contract.signed`, `contract.activated`, `contract.terminated` |
| Signature | `signature.requested`, `signature.viewed`, `signature.signed`, `signature.declined`, `signature.cancelled` |
| The rest | `customer.created`, `task.overdue`, `user.invited` |

---

## 9. The table map

One drawing with every table is a plate of spaghetti, so here are four. The lines to `ORGANIZATIONS`
are left out: a table that belongs to a company has `organization_id`, and that is all they would say.

**People and access**

```mermaid
erDiagram
    direction LR
    ORGANIZATIONS ||--o{ ORG_MEMBERSHIPS : has
    USERS ||--o{ ORG_MEMBERSHIPS : "works in"
    ORGANIZATIONS ||--o{ ORG_INVITES : invites
    ORGANIZATIONS ||--o{ TEAMS : has
    TEAMS |o--o{ USERS : members
    USERS ||--o{ PASSWORD_RESET_TOKENS : asks
    USERS ||--o{ EMAIL_VERIFICATION_TOKENS : confirms
    USERS ||--o{ MFA_BACKUP_CODES : keeps
    USERS ||..o{ AUTH_REFRESH_SESSIONS : "signed in"
    USERS ||..o{ AUTH_REFRESH_TOMBSTONES : "used tokens"
```

**Selling**

```mermaid
erDiagram
    COMPANIES |o--o{ LEADS : employs
    COMPANIES |o--o{ CUSTOMERS : employs
    CUSTOMERS |o--o{ DEALS : has
    PIPELINES ||--o{ PIPELINE_STAGES : columns
    DEALS |o--o{ TASKS : about
    CUSTOMERS |o--o{ TASKS : about
    DEALS |o--o{ QUOTES : has
    QUOTES ||--o{ QUOTE_LINE_ITEMS : lists
    QUOTES |o--o{ CONTRACTS : becomes
    DOCUMENT_TEMPLATES |o--o{ CONTRACTS : fills
    QUOTES |o--o{ SIGNATURE_REQUESTS : signs
    CONTRACTS |o--o{ SIGNATURE_REQUESTS : signs
```

**Talking and automating**

```mermaid
erDiagram
    direction LR
    WHATSAPP_ACCOUNTS ||--o{ CONVERSATIONS : receives
    CONVERSATIONS ||--o{ MESSAGES : contains
    LEADS |o--o{ CONVERSATIONS : writes
    CUSTOMERS |o--o{ CONVERSATIONS : writes
    USERS |o--o{ CONVERSATIONS : answers
    AUTOMATION_RULES ||--o{ AUTOMATION_RUNS : logs
    WEBHOOK_ENDPOINTS ||--o{ WEBHOOK_DELIVERIES : attempts
    OUTBOX_EVENTS ||..o{ WEBHOOK_DELIVERIES : causes
```

**Around the records**

```mermaid
erDiagram
    direction LR
    TAGS ||--o{ ENTITY_TAGS : marks
    USERS |o--o{ NOTES : writes
    USERS |o--o{ ACTIVITIES : does
    USERS |o--o{ FILE_ATTACHMENTS : uploads
    USERS ||--o{ NOTIFICATIONS : reads
    USERS |o--o{ AUDIT_LOGS : causes
    USERS |o--o{ SAVED_SEGMENTS : saves
    USERS |o--o{ IMPORT_JOBS : starts
    USERS |o--o{ SALES_GOALS : aims
    USERS |o--o{ LLM_USAGE : spends
```

Tables with no line at all: `products`, `custom_field_definitions`, `web_forms`, `api_keys`,
`stripe_events`, `fx_rates`.

**47 tables.** 45 are classes in `models.py`. The other two, `auth_refresh_sessions` and
`auth_refresh_tombstones`, are written with plain SQL in `app/sql_sessions.py` and used when there is
no Redis.

---

## 10. The fence: which tables the database guards

```mermaid
flowchart TB
    R["Request with a session"] --> O["get_current_org_id<br/>checks the membership"]
    O --> C["ContextVar<br/>the company of this request"]
    C --> B["Every BEGIN<br/>set_config app.current_org_id, local"]
    B --> P{"Policy tenant_isolation"}
    P -->|"same company"| Y["Rows"]
    P -->|"another company, or none set"| N["Nothing"]
```

The API connects as `crm_app`, a role that cannot bypass row-level security. The setting is local to
the transaction and disappears at `COMMIT`, so a pooled connection never carries one company into the
next request.

| Guard | Tables |
|---|---|
| Policy forced (31) | activities, api_keys, audit_logs, automation_rules, companies, contracts, conversations, custom_field_definitions, customers, deals, document_templates, entity_tags, file_attachments, import_jobs, leads, llm_usage, messages, notes, notifications, pipeline_stages, pipelines, products, quote_line_items, quotes, sales_goals, saved_segments, signature_requests, tags, tasks, teams, web_forms |
| Filtered in the code | automation_runs, email_verification_tokens, mfa_backup_codes, org_invites, org_memberships, organizations, outbox_events, password_reset_tokens, stripe_events, users, webhook_deliveries, webhook_endpoints, whatsapp_accounts |
| Shared by everyone | fx_rates |
| Session store | auth_refresh_sessions, auth_refresh_tombstones: only hashes of tokens, closed to every role but `crm_app` |

The second row is a choice with a reason. Sign-in has to read people and memberships before it knows
the company, an incoming WhatsApp message finds its company through the number, and the worker empties
the outbox for everybody in one pass.

---

## 11. Components

```mermaid
flowchart LR
    Browser["Browser"] --> Next["Next.js 16<br/>App Router, 7 languages"]
    Next -->|"cookie + X-CSRF-Token"| API

    subgraph BE["FastAPI"]
        API["Routers /api"] --> Deps["Guards: session,<br/>company, role"]
        API --> Svc["Services: AI, billing,<br/>quotes, exchange rates"]
        API --> Ev["record_event"]
        API --> Pdf["PDF drawn in process"]
    end

    subgraph DATA["Storage"]
        PG[("PostgreSQL 16<br/>RLS, outbox")]
        RD[("Redis 7<br/>limits, sessions, queue")]
        S3[("S3 / MinIO<br/>files")]
    end

    subgraph WK["Arq worker"]
        Jobs["Jobs and schedules"]
    end

    Deps --> PG
    Ev -->|"same transaction"| PG
    API --> RD
    API --> S3
    RD --> Jobs
    Jobs --> PG
    Jobs --> S3
    Svc --> LLM["AI model"]
    Svc <--> Stripe["Stripe"]
    Jobs --> LLM
    Jobs --> Out["Webhooks, WhatsApp,<br/>e-mail, ECB rates"]
```

---

## 12. Containers (docker compose)

```mermaid
flowchart LR
    fe["frontend<br/>next dev<br/>localhost:3030"] --> be["backend<br/>migrations, then uvicorn<br/>localhost:8001"]
    wk["worker<br/>arq"]
    be --> db[("db<br/>PostgreSQL 16<br/>localhost:5433")]
    be --> rd[("redis<br/>localhost:6380")]
    be --> mn[("minio<br/>localhost:9000<br/>console 9001")]
    be --> ol["ollama<br/>localhost:11434"]
    wk --> db
    wk --> rd
    wk --> mn
    wk --> ol
    pull["ollama-pull<br/>runs once"] -->|"downloads the model"| ol
```

The backend applies the migrations each time it starts. That is fine for one copy. With several,
run `alembic upgrade head` once per release instead.

---

## 13. Who can do what

```mermaid
flowchart LR
    V(("Visitor")) --> V1["Open the demo"]
    V --> V2["Ask the rooster"]
    V --> V3["Send a web form"]
    V --> V4["Sign a document by private link"]

    S(("Seller")) --> S1["Leads, customers, deals, tasks"]
    S --> S2["Quotes and contracts"]
    S --> S3["Inbox, notes, files"]
    S --> S4["AI score and assistant"]

    M(("Manager")) --> M1["Edit records of the whole company"]
    M --> M2["Pipelines, teams, goals, templates"]
    M --> M3["Audit log, trash"]

    A(("Admin")) --> A1["People and invitations"]
    A --> A2["Plan and billing"]
    A --> A3["API keys and webhooks"]
    A --> A4["Data protection, empty the trash"]
```

Each one also has everything of the one above, except the visitor. A seller reads the whole company
but edits only their own records.

---

## 14. Sequence: signing in, and a stolen token

```mermaid
sequenceDiagram
    actor U as Person
    participant W as Next.js
    participant A as FastAPI
    participant S as Session store
    participant D as PostgreSQL
    U->>W: e-mail, password, code if MFA is on
    W->>A: POST /api/auth/login
    A->>D: check the password, same time for an unknown e-mail
    A->>S: keep the refresh token
    A-->>W: cookies: access 15 min, refresh 30 days, csrf
    Note over W,A: every change sends X-CSRF-Token
    W->>A: POST /api/auth/refresh
    A->>S: is this token still live?
    alt live
        A->>S: swap it for a new one, remember the old for 5 min
        A-->>W: new cookies
    else already swapped
        A->>S: close every session of this person
        A-->>W: 401
    end
```

The session store is Redis when `REDIS_URL` starts with `redis://` or `rediss://`. With any other
value, such as `memory://`, it is PostgreSQL: a refresh token still works when the next request lands
on another machine. The tables keep only SHA-256 hashes.

---

## 15. Sequence: scoring a lead

```mermaid
sequenceDiagram
    actor U as Person
    participant A as FastAPI
    participant R as Redis queue
    participant W as Worker
    participant M as AI model
    participant D as PostgreSQL
    U->>A: score this lead
    alt now
        A->>M: company, budget, stage and notes, no name
        A->>D: score, reason, next action, audit line
        A-->>U: the result
    else in the background
        A->>R: job score_lead
        A-->>U: 202, job id
        R->>W: score_lead
        W->>M: company, budget, stage and notes, no name
        W->>D: score, reason, next action, audit line
    end
    Note over A,M: no model, or a failed answer: a rule-based score
```

---

## 16. Sequence: an event leaves the building

```mermaid
sequenceDiagram
    participant A as FastAPI
    participant D as PostgreSQL
    participant W as Worker
    participant R as Redis queue
    participant E as Your server
    A->>D: the change and its event, one transaction
    loop every 5 seconds
        W->>D: take events, FOR UPDATE SKIP LOCKED
        W->>W: run the automations
        W->>R: one job per webhook that listens
        W->>D: done, or one more failed attempt
    end
    R->>W: deliver_webhook
    W->>E: POST signed with HMAC-SHA256
    alt 2xx
        W->>D: delivered, failures back to 0
    else error or timeout
        W->>D: failed, failures + 1
        W->>R: again later, up to 8 tries
    end
```

An event that fails waits 2, 4, 8 seconds and so on. After ten attempts it stays in the table with
its last error, and admins find it under `GET /api/outbox?status=failed`. A job that runs out of tries
goes to the list `arq:dead`, which only a platform operator can read.

---

## 17. Sequence: paying

```mermaid
sequenceDiagram
    actor U as Admin
    participant A as FastAPI
    participant S as Stripe
    participant D as PostgreSQL
    U->>A: choose a plan
    A->>S: create a Checkout session
    A-->>U: go to Stripe
    U->>S: card details, which never touch this app
    S->>A: signed webhook
    A->>D: was this event seen before?
    alt seen
        A-->>S: 200, nothing changes
    else new
        A->>D: new plan and audit line
        A-->>S: 200
    end
```

| Plan | Person / month | People | AI credits / month |
|---|---|---|---|
| Free | €0 | 2 | 50 |
| Standard | €19 | 10 | 500 |
| Business | €39 | no limit | 2,000 |
| Premium | €59, 14 days free | no limit | no limit |

Paying by the year takes 20% off. The source is `backend/app/billing/catalog.py`.

---

## 18. States: deal, quote, contract, signature, webhook

**Deal.** The usual road. The board lets you drop a card on any column, so a lost deal can come back.

```mermaid
stateDiagram-v2
    [*] --> new
    new --> qualified
    qualified --> proposal_sent
    proposal_sent --> negotiation
    negotiation --> won
    new --> lost
    qualified --> lost
    proposal_sent --> lost
    negotiation --> lost
    won --> [*]
    lost --> [*]
```

**Quote.** `expired` exists in the database, but nothing sets it yet.

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> sent
    sent --> accepted
    sent --> declined
    accepted --> [*]
    declined --> [*]
```

**Contract.** Same remark about `expired`.

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> sent
    sent --> signed
    signed --> active
    signed --> terminated
    active --> terminated
    terminated --> [*]
```

**Signature.** The signer opens a private link, no account needed. Signing also moves the quote to
`accepted` or the contract to `signed`.

```mermaid
stateDiagram-v2
    [*] --> drafted
    drafted --> sent
    sent --> viewed
    sent --> signed
    viewed --> signed
    sent --> declined
    viewed --> declined
    drafted --> cancelled
    sent --> cancelled
    viewed --> cancelled
    signed --> [*]
    declined --> [*]
    cancelled --> [*]
```

**Webhook endpoint.** It pauses itself after ten failures in a row. One delivery that works sets the count back to zero, and an admin can switch a paused one on again.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> active
    active --> paused : ten failures
    paused --> active : admin
```

---

## 19. With a worker, and without one

```mermaid
flowchart LR
    Q{"REDIS_URL starts with<br/>redis:// or rediss://?"}
    Q -->|yes| F["Full install"]
    Q -->|"no, e.g. memory://"| L["Light install<br/>the hosted demo"]
    F --> F1["Sessions and limits in Redis"]
    F --> F2["Jobs in the Arq queue"]
    L --> L1["Sessions in PostgreSQL"]
    L --> L2["Limits in the memory<br/>of each process"]
    L --> L3["Scores and PDFs made<br/>while you wait"]
    L --> L4["The rest of the jobs<br/>do not run"]
```

| Job | When | Without a worker |
|---|---|---|
| `drain_outbox` | every 5 s | events wait in the table |
| `deliver_webhook`, `send_email`, `send_whatsapp_message`, `mirror_whatsapp_media`, `mark_whatsapp_read` | on request | not available |
| `process_import` | on request | not available |
| `generate_quote_pdf`, `generate_contract_pdf`, `generate_deal_pdf` | on request, saved as a file of the record | `GET /api/quotes/{id}/pdf` and its two siblings return the file at once and store nothing |
| `score_lead` | on request | scored inside the request |
| `scan_stale_leads` | every hour | not run |
| `prune_expired_invites` | 03:17 UTC | not run |
| `prune_webhook_deliveries` | 03:41 UTC | not run |
| `enforce_retention` | 04:23 UTC | not run |
| `refresh_fx_rates` | at start and 05:11 UTC | built-in rates |
| `scan_overdue_tasks` | 06:07 UTC | not run |

---

## 20. The demo: one click, one company

```mermaid
sequenceDiagram
    actor V as Visitor
    participant W as Next.js
    participant A as FastAPI
    participant D as PostgreSQL
    V->>W: Open the demo
    W->>A: POST /api/auth/demo with the language
    A->>D: delete workspaces older than 24 h, or the oldest above 100
    A->>D: company and its admin, password known to nobody
    Note over A,D: new transaction, app.current_org_id = this company
    A->>D: sample rows, one INSERT per table, dates counted from now
    A-->>W: session cookies
    W-->>V: Dashboard
```

What a visitor touches falls in one of three groups:

```mermaid
flowchart LR
    C["Click in a demo"] --> K{"Would it reach<br/>somebody outside?"}
    K -->|no| R["Real<br/>deals, quotes, contracts, tasks,<br/>notes, goals, tags, trash, PDF"]
    K -->|"yes, and it can be played"| S["Played<br/>WhatsApp: the customer answers<br/>Signature: only in your browser<br/>Forms: a token the web cannot use"]
    K -->|"yes, and it cannot"| X["Closed, 403<br/>invitations, webhooks, API keys, billing,<br/>uploads, imports, new companies,<br/>connecting a WhatsApp number"]
```

A signing link made in a demo answers `404` to everybody else. Otherwise a stranger could write any
text, put our address on it and send it around.

A workspace has 40 AI actions and 400 changes. `SHARED_AI_DAILY_LIMIT` (500) caps the AI answers of all demos
and the landing page chat in one day; after that, ready answers take over. The code is in `backend/app/demo/`.

---

## 21. The rooster: what he reads, what he says

```mermaid
flowchart TB
    G["Question on the landing page"] --> G1{"Model reachable?"}
    G1 -->|yes| G2["Model + the facts of the product<br/>chatbot.py"]
    G1 -->|no| G3["Ready answer by topic, 7 languages<br/>chatbot_answers.py"]

    Y["Question inside the app"] --> Y0["Credits left this month?<br/>ai_credits.py"]
    Y0 --> Y1["Brief: 20 deals, 10 leads, 10 tasks,<br/>won this month and last<br/>ai_context.py"]
    Y1 --> Y2{"Model reachable?"}
    Y2 -->|yes| Y3["Model, streamed"]
    Y2 -->|no| Y4["One plain sentence<br/>in the language of the page"]

    G2 --> H["Language and plain text<br/>ai_language.py"]
    Y3 --> H
    H --> P["Paragraphs and lists<br/>plain-text.ts"]
```

The brief is read behind the fence, so it can only hold rows of one company. The model gets text and
returns text: it has no tool to change a record.

---

## 22. The front end

```mermaid
flowchart TB
    M["middleware.ts<br/>picks the language"] --> L["app/[locale]"]
    L --> P1["Landing, pricing,<br/>legal pages, sign-in"]
    L --> P2["(app): dashboard, hoje, pipeline,<br/>inbox, quotes, contracts and more"]
    L --> P3["sign/[token], invite/[token]"]

    P1 --> C1["components/landing"]
    P1 --> C2["components/marketing"]
    P2 --> C3["components/dashboard"]
    P2 --> C4["components/*.tsx<br/>one file per panel"]
    C1 --> R["components/rooster<br/>one picture and a shader"]
    C2 --> R
    C3 --> U["components/ui"]
    C4 --> U

    C3 --> H["lib/use-*.ts<br/>React Query, one per resource"]
    C4 --> H
    H --> A["lib/api.ts<br/>cookies, CSRF, one shared refresh"]
    A --> T["lib/api-types.ts<br/>generated from openapi.json"]
```

`messages/` holds the texts, one file per language, all with the same keys. In production the browser
calls `/api` on the address of the site, and Next.js passes it on to `API_PROXY_URL`.
