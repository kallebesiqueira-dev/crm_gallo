<a href="https://gallo-crm.vercel.app/en"><img src="frontend/public/landing/og.jpg" alt="Gallo CRM. Wake up selling." width="100%"></a>

<h1>Gallo CRM</h1>

A CRM that opens on the next thing to do, not on a report. It follows a deal from the first hello to the signature, in seven languages, and every company's data is fenced off inside the database itself.

**[Open the demo](https://gallo-crm.vercel.app/en)**, one click, no password · [Watch how it works](docs/media/how-it-works.mp4) · [Public API](docs/api/v1.md) · [All 17 UML chapters](docs/UML.md)

[![Backend](https://github.com/kallebesiqueira-dev/crm_gallo/actions/workflows/backend.yml/badge.svg)](https://github.com/kallebesiqueira-dev/crm_gallo/actions/workflows/backend.yml)
[![Frontend](https://github.com/kallebesiqueira-dev/crm_gallo/actions/workflows/frontend.yml/badge.svg)](https://github.com/kallebesiqueira-dev/crm_gallo/actions/workflows/frontend.yml)

<a href="docs/media/morning.mp4"><img src="docs/media/morning.webp" alt="Film: the landing page, one click into the demo, a task done, and a deal dragged to Won while the golden egg grows" width="100%"></a>

<sub>Recorded in the running app. Click for the full-quality film.</sub>

---

## This README is a morning

| | |
|---|---|
| **05:00** | [Why a rooster](#0500--why-a-rooster) |
| **06:00** | [The demo opens](#0600--the-demo-opens) |
| **06:20** | [From shell to gold: what it does](#0620--from-shell-to-gold) |
| **07:00** | [The fence: how it is built](#0700--the-fence) |
| **08:00** | [Drawings of the henhouse (UML)](#0800--drawings-of-the-henhouse) |
| **09:00** | [Keep your own: run it](#0900--keep-your-own) |
| **10:00** | [Around the yard: folders, tests, deploy](#1000--around-the-yard) |
| **Night** | [Who guards the door](#night--who-guards-the-door) |

---

## 05:00 · Why a rooster

Deals are rarely lost to a competitor. They are lost to a Tuesday when nobody called back.

So the first thing on the screen is one deal, the one that is late or due today, with its value, the person and the action. The numbers come after. The mascot has the right job for it: he makes noise at the hour when something has to happen.

<img src="docs/screenshots/dashboard.webp" alt="Dashboard: the next step on a sunrise panel, revenue by month, and the pipeline drawn as five eggs" width="100%">

The pipeline is **the nest**. Each stage is an egg, and the bigger the egg, the more money sits in that stage. When a deal is won the golden one grows.

## 06:00 · The demo opens

A shared demo account goes stale in a day, and whatever one visitor types is what the next one reads. Here each click builds a company of its own.

<a href="docs/media/how-it-works.mp4"><img src="docs/media/how-it-works.webp" alt="Film: a click creates a private workspace, row-level security separates two companies, an event travels through the outbox, and the workspace is removed after 24 hours" width="100%"></a>

- **Always today.** 4 companies, 6 customers, 10 leads, 20 deals, 4 quotes and 6 tasks, with every date counted from the moment of the click.
- **Yours alone.** Break it, rename it, win everything. Nobody else sees it.
- **Contained.** A demo visitor cannot send invitations, messages or webhooks, create API keys or start a payment.
- **Gone in 24 hours.** Expired workspaces are deleted when the next visitor arrives. At 300 live ones, the oldest makes room.

The code is one file: [`backend/app/demo.py`](backend/app/demo.py). In your own install, `DEMO_ENABLED=true` turns it on.

> The hosted demo has no background worker, so PDFs and e-mails are only produced in a full install.

## 06:20 · From shell to gold

<img src="frontend/public/landing/row.webp" alt="Five eggs on pedestals, from white to gold" width="100%">

| Stage | What the app does there |
|---|---|
| **Hello** | Web forms, CSV and XLSX import, a chat on the landing page. AI scores each lead and explains why; without a model, a rule-based score takes over. |
| **Talk** | A shared WhatsApp inbox on the official Cloud API. Notes, files and a timeline on every record. |
| **Quote** | Versioned quotes from a product catalogue, templates with merge fields, PDF, in EUR, CHF, USD or GBP. |
| **Deal** | Contracts and e-signature by private link. Follow-ups with a type and a date, so nothing is parked without a next step. |
| **Golden egg** | Goals, win rate, time to close, revenue by month, ranking by person. |

All along the way: teams and roles, tags, saved views, custom fields, duplicate merge, trash with restore, no-code automations, signed webhooks, a [public REST API](docs/api/v1.md), Stripe billing and GDPR export and erasure.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/pipeline.webp" alt="Pipeline board with one egg per column"><br><b>Pipeline.</b> Drag a card. It lands on top of its new column.</td>
<td width="50%"><img src="docs/screenshots/today.webp" alt="Today screen listing late and due follow-ups and tasks"><br><b>Today.</b> Late, due, and deals nobody has planned.</td>
</tr>
<tr>
<td><img src="docs/screenshots/quotes.webp" alt="List of quotes with totals and status"><br><b>Quotes.</b> Numbered, versioned, with a state.</td>
<td><img src="docs/screenshots/dashboard-dark.webp" alt="Dashboard in the dark theme"><br><b>Before dawn.</b> The dark theme.</td>
</tr>
</table>

<p align="center"><img src="docs/screenshots/phone-dashboard.webp" alt="Dashboard on a phone" width="260">&nbsp;&nbsp;&nbsp;<img src="docs/screenshots/phone-pipeline.webp" alt="Pipeline on a phone" width="260"></p>

## 07:00 · The fence

The question that keeps a multi-tenant app awake is what happens the day someone forgets a `WHERE`. Here the answer is: nothing. The API connects as a role that cannot bypass row-level security, and each transaction starts by saying which company it speaks for.

```python
# backend/app/database.py, simplified
@event.listens_for(engine.sync_engine, "begin")
def apply_tenant(conn):
    conn.exec_driver_sql(f"SELECT set_config('app.current_org_id', '{org_id}', true)")
```

```sql
CREATE POLICY tenant_isolation ON deals
  USING (organization_id = NULLIF(current_setting('app.current_org_id', true), '')::uuid);
ALTER TABLE deals FORCE ROW LEVEL SECURITY;
```

```mermaid
flowchart LR
    P([Person]) --> N["Next.js 16<br/>React 19, 7 languages"]
    N -->|"cookie + CSRF token"| A["FastAPI<br/>260 operations"]
    A -->|"role crm_app, RLS on"| D[("PostgreSQL<br/>45 tables")]
    A --> R[("Redis<br/>cache, limits, queue")]
    R --> W["Worker (Arq)<br/>scores, PDF, e-mail"]
    W --> D
    W --> X["Webhooks · WhatsApp<br/>Resend · ECB rates"]
    A --> M["AI model<br/>OpenAI-compatible, Ollama<br/>or Anthropic"]
    A --> S["Stripe"]
    W --> F[("S3 storage")]
```

Three decisions worth stealing:

1. **Events are written with the data.** A won deal and its `deal.won` event share one transaction. The worker picks events up with `FOR UPDATE SKIP LOCKED`, retries with a growing delay, and moves the hopeless ones to a dead-letter queue.
2. **Edits carry a version.** Two people on the same deal cannot silently overwrite each other: the second save gets a `412` and the fresh record.
3. **The types are generated.** The API schema produces the TypeScript types, and CI fails if they drift apart.

## 08:00 · Drawings of the henhouse

<details open>
<summary><b>Sequence: one click to a private workspace</b></summary>

```mermaid
sequenceDiagram
    actor V as Visitor
    participant W as Next.js
    participant A as FastAPI
    participant D as PostgreSQL
    V->>W: Open the demo
    W->>A: POST /api/auth/demo {locale}
    A->>D: delete workspaces older than 24 h
    A->>D: insert organization, admin without a password
    Note over A,D: new transaction, app.current_org_id = this workspace
    A->>D: companies, deals, quotes, tasks dated from now
    A-->>W: session cookies
    W-->>V: Dashboard
```
</details>

<details>
<summary><b>State: the life of a deal</b></summary>

```mermaid
stateDiagram-v2
    [*] --> New
    New --> Qualified
    Qualified --> ProposalSent: quote sent
    ProposalSent --> Negotiation
    Negotiation --> Won: golden egg
    New --> Lost
    Qualified --> Lost
    ProposalSent --> Lost
    Negotiation --> Lost
    Won --> [*]
    Lost --> [*]
```
</details>

<details>
<summary><b>Class: the core of the model</b></summary>

```mermaid
classDiagram
    class Organization { +name +plan +default_currency }
    class User { +email +mfa_enabled +is_demo }
    class OrgMembership { +role }
    class Company { +name +industry }
    class Customer { +first_name +last_name }
    class Lead { +stage +ai_score +version }
    class Deal { +value +stage +next_action_at +version }
    class Quote { +number +version +status +total }
    class Contract { +status }
    class Task { +due_date +priority }
    Organization "1" --> "*" OrgMembership
    User "1" --> "*" OrgMembership
    Organization "1" --> "*" Company
    Company "1" --> "*" Customer
    Lead ..> Customer : becomes
    Customer "1" --> "*" Deal
    Deal "1" --> "*" Quote
    Quote ..> Contract : becomes
    Customer "1" --> "*" Task
```
</details>

The other chapters, with every table, enumeration and flow, are in **[docs/UML.md](docs/UML.md)**.

## 09:00 · Keep your own

You need Docker. Nothing else.

```bash
git clone https://github.com/kallebesiqueira-dev/crm_gallo
cd crm_gallo
cp .env.example .env      # set JWT_SECRET: openssl rand -hex 48
docker compose up --build
```

Open <http://localhost:3030>. The first account you register is the admin. The API and its docs are at <http://localhost:8001/docs>.

<details>
<summary><b>Without Docker</b></summary>

PostgreSQL 16+ and Redis 7 have to be running.

```bash
# API
cd backend
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8001

# App
cd frontend
npm ci
NEXT_PUBLIC_API_URL=http://localhost:8001 npm run dev -- -p 3030
```

After changing an endpoint or a schema, refresh the generated files and commit them:

```bash
cd backend  && python -m scripts.dump_openapi > openapi.json
cd frontend && npm run gen:api-types
```

A migration that creates a table must also `GRANT` it to `crm_app`; the runtime role does not inherit access.
</details>

<details>
<summary><b>Settings that matter</b></summary>

| Variable | What it does |
|---|---|
| `JWT_SECRET` | Required, 32 characters or more. The API refuses to start in production with a weak one. |
| `DATABASE_URL`, `APP_DATABASE_URL` | The owner role for migrations, and the fenced role for the app. |
| `REDIS_URL` | Limits, cache and the queue. |
| `DEMO_ENABLED` | Opens the one-click demo. |
| `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_API_KEY` | `openai_compat`, `ollama` or `anthropic`. Optional. |
| `EMAIL_PROVIDER` | `console`, `resend` or `smtp`. |
| `STRIPE_SECRET_KEY`, `STRIPE_PRICE_*` | Paid plans. The free plan works without them. |
| `S3_*` | Attachments. MinIO is included for development. |
| `MFA_REQUIRED_FOR_PRIVILEGED` | Admins and managers must use a second factor. |
| `NEXT_PUBLIC_SITE_URL` | Your address, for the sitemap and link previews. |

The rest is commented in [`.env.example`](.env.example).
</details>

## 10:00 · Around the yard

```
backend/
  app/api/          one router per resource
  app/demo.py       the one-click workspace
  app/services/     AI, exchange rates, quotes, billing
  app/worker/       jobs, schedules, dead letters
  alembic/          migrations, the only owner of the schema
  tests/            pytest, running as the fenced role
frontend/
  src/app/[locale]/ landing, sign-in, and the app under (app)/
  src/components/   landing/ · dashboard/ · rooster/ · ui/ · one file per panel
  messages/         seven languages, same keys (checked in CI)
  art/render.py     the 3D set, modelled in code
docs/               UML, API reference, films, screenshots
```

**Tests.** `pytest` for the API (more than 700), `vitest` for the app, and a Playwright run that registers, signs in and creates a lead. CI also runs type checks, unused-code checks, dependency audits, image scans and secret scans.

```bash
docker compose run --rm backend pytest -q
cd frontend && npx tsc --noEmit && npm run lint && npm run knip && npm test
```

**Deploy.** The demo runs as two Vercel projects, `frontend/` and `backend/`, with Neon as the database; production deploys apply the migrations. For everything, including the worker, use the Docker images.

**The pictures.** The eggs, the nest and the alarm clock are not stock images. [`frontend/art/render.py`](frontend/art/render.py) models and lights them with Blender's Python module, so anyone can render the set again in another size or another dawn.

**The rooster moves.** He follows the pointer, blinks, crows and weighs the two eggs, and he runs the chat in the corner. It is one still picture bent by a small shader ([`frontend/src/components/rooster/rig.ts`](frontend/src/components/rooster/rig.ts)), with springs for the comb and the wattles. Without WebGL, or with reduced motion, the picture simply stays still.

<img src="frontend/public/landing/clock.webp" alt="Alarm clock with a rooster comb" width="24%"> <img src="frontend/public/landing/nest.webp" alt="Nest with a golden egg" width="24%"> <img src="frontend/public/landing/chat.webp" alt="Two chat bubbles with golden eggs as dots" width="24%"> <img src="frontend/public/landing/quote.webp" alt="Stack of paper with a golden seal" width="24%">

## Night · Who guards the door

| Threat | Guard |
|---|---|
| One company reading another | Row-level security, forced, on every company table |
| Stolen session | Tokens in httpOnly cookies, CSRF token, refresh rotation that detects reuse |
| Stolen password | TOTP second factor with encrypted secrets and backup codes |
| Guessing | Limits on login, sign-up, reset and AI; same answer and timing for unknown e-mails |
| Leaked API key | Only a hash is stored; keys have scopes and can be revoked |
| Fake webhooks | HMAC signatures, both ways |
| "Who did that?" | An audit line in the same transaction as the change |

Found a hole in the fence? Write to [kallebesiqueira@gmail.com](mailto:kallebesiqueira@gmail.com) before opening an issue.

---

[AGPL-3.0-or-later](LICENSE). Use it, change it, host it. If you run a changed version as a service, publish your changes. A commercial licence is available.

Made by **[Kallebe Gallo](https://github.com/kallebesiqueira-dev)**, full-stack AI engineer and co-founder of [CTRL Agency](https://ctrlagency.dev) · [LinkedIn](https://www.linkedin.com/in/kallebe-gallo-a55b01211)
