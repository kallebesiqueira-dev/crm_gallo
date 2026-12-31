<a href="https://gallo-crm.vercel.app/en"><img src="frontend/public/landing/og.jpg" alt="Gallo CRM. Wake up selling." width="100%"></a>

<h1>Gallo CRM</h1>

A CRM that opens on the next thing to do. It follows a deal from the first hello to the signature, in seven languages, and the database itself keeps one company away from another.

**[Open the demo](https://gallo-crm.vercel.app/en)**, one click, no password · [Five-minute tour](docs/demo.md) · [How it works, the film](docs/media/how-it-works.mp4) · [UML](docs/UML.md) · [Public API](docs/api/v1.md)

FastAPI · PostgreSQL with row-level security · Redis · Next.js 16 · React 19 · TypeScript · Docker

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
| **06:40** | [The rooster answers](#0640--the-rooster-answers) |
| **07:00** | [The fence: how it is built](#0700--the-fence) |
| **08:00** | [Drawings of the henhouse (UML)](#0800--drawings-of-the-henhouse) |
| **09:00** | [Keep your own: run it](#0900--keep-your-own) |
| **10:00** | [Around the yard: folders, tests, deploy](#1000--around-the-yard) |
| **Night** | [Who guards the door](#night--who-guards-the-door) |

---

## 05:00 · Why a rooster

Some deals die on a Tuesday, because nobody called back.

So the first screen shows one deal: the one that is late or due, what it is worth and what to do about it. The numbers come after. A rooster is the right animal for the job. He makes noise at the hour when something has to happen, and he has never asked for a report.

<img src="docs/screenshots/dashboard.webp" alt="Dashboard: the next step on a sunrise panel, revenue by month, and the pipeline drawn as five eggs" width="100%">

The pipeline is **the nest**. Each stage is an egg, and the bigger the egg, the more money sits in it. Win a deal and the golden one grows.

## 06:00 · The demo opens

A shared demo account goes stale in a day, and whatever one visitor types is what the next one reads. Here each click builds a company of its own.

<a href="docs/media/how-it-works.mp4"><img src="docs/media/how-it-works.webp" alt="Film: a click creates a private workspace, row-level security separates two companies, a WhatsApp message gets an answer without leaving the server, an event travels through the outbox, and the workspace is removed after 24 hours" width="100%"></a>

- **Always today.** A small lighting company in the middle of its week: leads, a pipeline, a year of closed deals, quotes, contracts, WhatsApp threads, two colleagues. Every date is counted from the moment of the click, and the deals have names in your language.
- **Yours alone.** Break it, rename it, win everything. Nobody else sees it.
- **Contained.** Nothing reaches a real customer. WhatsApp is played out: you write, the customer answers. A signing link opens only in the browser that made it. Invitations, uploads, imports, webhooks, API keys and payments stay closed, and the app says so.
- **Gone in 24 hours.** Expired workspaces are deleted when the next visitor arrives. At 100 live ones, the oldest makes room.
- **Rationed.** Each workspace gets 40 AI actions and 400 changes. All demos and the landing page chat also share a daily AI budget; when it runs out, ready answers take over.

Showing it to somebody? There is a [five-minute script](docs/demo.md), with what to click and what to say. The code is in [`backend/app/demo`](backend/app/demo), and `DEMO_ENABLED=true` opens it in your own install.

> The hosted demo runs without a background worker. PDFs and lead scores are made while you wait. E-mails, imports, webhooks and new automation rules need the full install.

## 06:20 · From shell to gold

<img src="frontend/public/landing/row.webp" alt="Five eggs on pedestals, from white to gold" width="100%">

| Stage | What the app does there |
|---|---|
| **Hello** | Web forms, CSV and XLSX import. A score from 0 to 100 for each lead, with the risk and the next step. The AI model gives it; without one, fixed rules do. |
| **Talk** | A shared WhatsApp inbox on the official Cloud API. Notes, files and a timeline next to the deal. |
| **Quote** | Numbered, versioned quotes. Lines come from the product catalogue. PDF. EUR, CHF, USD or GBP. |
| **Deal** | Contracts from templates, signed by private link (a simple signature, and the page says so). Every deal can carry a next step with a date; the ones without get their own list. |
| **Golden egg** | Goals, conversion rate, sales cycle, revenue by month, ranking by person. |

All along the way: teams and roles, tags, saved views, custom fields, duplicate merge, trash with restore, no-code automations, signed webhooks, a [public REST API](docs/api/v1.md), Stripe billing and GDPR export and erasure.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/pipeline.webp" alt="Pipeline board with one egg per column"><br><b>Pipeline.</b> Drag a card. It lands on top of its new column.</td>
<td width="50%"><img src="docs/screenshots/today.webp" alt="Today screen listing late and due follow-ups and tasks"><br><b>Today.</b> Late, due, and deals nobody has planned.</td>
</tr>
<tr>
<td><img src="docs/screenshots/quotes.webp" alt="List of quotes with totals and status"><br><b>Quotes.</b> Numbered, versioned, and on paper in one click.</td>
<td><img src="docs/screenshots/inbox.webp" alt="WhatsApp inbox with a customer asking for the contract"><br><b>WhatsApp.</b> The whole team, one inbox. In the demo, customers write back.</td>
</tr>
</table>

<img src="docs/screenshots/dashboard-dark.webp" alt="Dashboard in the dark theme" width="100%">

<sub>Before dawn: the dark theme.</sub>

<p align="center"><img src="docs/screenshots/phone-dashboard.webp" alt="Dashboard on a phone" width="260">&nbsp;&nbsp;&nbsp;<img src="docs/screenshots/phone-pipeline.webp" alt="Pipeline on a phone" width="260"></p>

## 06:40 · The rooster answers

He speaks the language of the page. Three visitors, three languages, same bird:

<a href="docs/media/answers.mp4"><img src="docs/media/answers.webp" alt="Film: three phones side by side; the rooster answers one visitor in English, one in Portuguese and one in Italian" width="100%"></a>

<sub>Recorded with the AI switched off, so these are his ready answers. They exist in all seven languages.</sub>

He works two shifts:

- **At the gate**, on the landing page, he knows the plans, the security and how to start. What he does not know, he is told to admit.
- **In the yard**, inside the app, he reads a short brief before each answer: up to 20 open deals, ten leads, ten tasks, and what was won this month and last. He suggests and writes. He cannot change a record.

**He needs a model to think.** Any provider that speaks the OpenAI format will do. With Groq, two variables on the API are enough:

```bash
LLM_PROVIDER=openai_compat
LLM_API_KEY=your-key
# already the defaults; set both for another provider
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=openai/gpt-oss-120b
```

Mistral and Gemini are in [`.env.example`](.env.example), next to Anthropic and a local Ollama. Without a model the gate uses ready answers, lead scores follow fixed rules, and in the yard he says, in your language, that he cannot answer.

```mermaid
sequenceDiagram
    actor P as Person
    participant W as Panel
    participant A as FastAPI
    participant D as PostgreSQL
    participant M as AI model
    P->>W: Which deals are at risk?
    W->>A: question, page language
    A->>D: read the brief, inside the fence
    D-->>A: this company's rows only
    A->>M: rules + brief + language
    M-->>A: answer, piece by piece
    A-->>W: stream
    W-->>P: clean paragraphs and lists
    Note over A,M: if the model is down, a plain sentence in the same language
```

Models love asterisks and hashes, even when asked to stop. [`plain-text.ts`](frontend/src/lib/plain-text.ts) turns them into real lists while the words are still arriving.

<img src="docs/media/come-in.webp" alt="The sign-in page: the rooster holds a golden egg and waves you in with the other hand" width="300" align="right">

**He is one picture.** The turn of the head, the blink, the crowing the swing of the comb and the hand that waves you in come from a small shader that bends a still image ([`rig.ts`](frontend/src/components/rooster/rig.ts)). Without WebGL, or with reduced motion, he stands still.

<br clear="right">

## 07:00 · The fence

Many companies, one database. What happens the day someone forgets a `WHERE`? The deals of the others stay invisible. The API connects as a role that cannot bypass row-level security, and each transaction starts by saying which company it speaks for. Say nothing and you see nothing.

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

The policy is forced on 31 tables: customers, leads, deals, quotes, contracts, messages, files and the rest of the daily work. A few that are needed before the company is known, such as people, memberships and the event queue, are filtered in the code. [The list of both](docs/UML.md#10-the-fence-which-tables-the-database-guards) is public, so you can argue with it.

```mermaid
flowchart LR
    P([Person]) --> N["Next.js 16<br/>React 19, 7 languages"]
    N -->|"cookie + CSRF token"| A["FastAPI<br/>260+ operations"]
    A -->|"role crm_app, RLS on"| D[("PostgreSQL<br/>47 tables")]
    A --> R[("Redis<br/>cache, limits, queue")]
    R --> W["Worker (Arq)<br/>events, e-mail, imports"]
    W --> D
    W --> X["Webhooks · WhatsApp<br/>Resend · ECB rates"]
    A --> M["AI model<br/>OpenAI-compatible, Ollama<br/>or Anthropic"]
    A --> S["Stripe"]
    W --> F[("S3 storage")]
```

Three decisions worth stealing:

1. **Events are written with the data.** A won deal and its `deal.won` event share one transaction. The worker picks events up with `FOR UPDATE SKIP LOCKED`, waits longer after each failure, and after ten sets the hopeless ones aside with their last error.
2. **Edits carry a version.** Two people on the same deal cannot silently overwrite each other: the second save gets a `412`.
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
    Qualified --> ProposalSent
    ProposalSent --> Negotiation
    Negotiation --> Won: golden egg
    New --> Lost
    Qualified --> Lost
    ProposalSent --> Lost
    Negotiation --> Lost
    Won --> [*]
    Lost --> [*]
```

That is the usual road. The board lets you drop a card anywhere, so a lost deal can come back.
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

The rest is in **[docs/UML.md](docs/UML.md)**: every class, the table maps, sign-in, webhooks, payments, signatures and the front end.

## 09:00 · Keep your own

You need Docker.

```bash
git clone https://github.com/kallebesiqueira-dev/crm_gallo
cd crm_gallo

# .env with fresh passwords in every blank
sed -e "s/CHANGE_ME/$(openssl rand -hex 16)/" \
    -e "s/^JWT_SECRET=.*/JWT_SECRET=$(openssl rand -hex 48)/" .env.example > .env

docker compose up --build
```

On Windows, run it in Git Bash or WSL. A plain copy of `.env.example` will not start: the migrations refuse the placeholder password. The first start also downloads a local AI model of about 2 GB.

Open <http://localhost:3030>. The first account goes straight in. The next ones confirm by e-mail; until you configure a sender, the link is printed in the log of the backend. Everyone who signs up owns a company of their own; colleagues join by invitation. The API answers at <http://localhost:8001/docs>.

<details>
<summary><b>Without Docker</b></summary>

Python 3.12, Node 24, PostgreSQL 16 with a superuser `crm` (password `crm`) that owns a database `crm`, and Redis 7 on its usual port.

```bash
# API
cd backend
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export APP_DATABASE_URL=postgresql+asyncpg://crm_app:choose-one@localhost:5432/crm
export CORS_ORIGINS=http://localhost:3030
alembic upgrade head                              # creates the role crm_app with that password
uvicorn app.main:app --reload --port 8001

# Worker: same folder and variables, second terminal
arq app.worker.settings.WorkerSettings

# App, third terminal
cd frontend
npm ci
NEXT_PUBLIC_API_URL=http://localhost:8001 npm run dev -- -p 3030
```

Files and imports also need an S3 address in `S3_ENDPOINT_URL`.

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
| `DATABASE_URL`, `APP_DATABASE_URL` | The owner role for migrations, and the fenced role for the app. Without the second one there is no fence, so production refuses to start. |
| `REDIS_URL` | Limits, cache, sessions and the queue. `memory://` runs without Redis and without a worker. |
| `DEMO_ENABLED` | Opens the one-click demo. Off by default. |
| `SHARED_AI_DAILY_LIMIT` | AI answers a day for all demos and the landing page chat together. 500 by default. |
| `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | The AI model, [as above](#0640--the-rooster-answers). Docker uses the local one. |
| `EMAIL_PROVIDER` | `console`, `resend` or `smtp`. |
| `STRIPE_SECRET_KEY`, `STRIPE_PRICE_*` | Paid plans. The free plan works without them. |
| `S3_*` | Files and imports. MinIO is included for development. |
| `MFA_REQUIRED_FOR_PRIVILEGED` | Admins and managers must use a second factor. |
| `NEXT_PUBLIC_SITE_URL` | Your address, for the sitemap and link previews. |

The rest is commented in [`.env.example`](.env.example).
</details>

## 10:00 · Around the yard

```
backend/
  app/api/          one router per resource
  app/demo/         the one-click workspace and its sample company
  app/services/     AI, exchange rates, quotes, billing
  app/pdf/          quotes, contracts and deals on paper
  app/worker/       jobs, schedules, dead letters
  alembic/          migrations, the only owner of the schema
  tests/            pytest, running as the fenced role
frontend/
  src/app/[locale]/ landing, sign-in, and the app under (app)/
  src/components/   landing/ · dashboard/ · rooster/ · ui/ · one file per panel
  src/lib/          API client, generated types, one hook per resource
  messages/         seven languages, same keys (checked in CI)
  art/render.py     the 3D set, modelled in code
docs/               UML, API reference, demo script, films, screenshots
```

**Tests.** `pytest` for the API (more than 700), `vitest` for the app, and a Playwright run that registers, signs in and creates a lead. CI also runs type checks, unused-code checks, dependency audits, image scans and secret scans.

```bash
docker compose run --rm backend pytest -q
cd frontend && npx tsc --noEmit && npm run lint && npm run knip && npm test -- --run
```

**Deploy.** The demo runs as two Vercel projects, `frontend/` and `backend/`, with Neon as the database; production deploys apply the migrations. For everything, including the worker, use the Docker images.

**The light on the cards.** Edges glow near the pointer and a click sends a ring across the page. The idea comes from MagicBento by [React Bits](https://reactbits.dev); here it is one small component, [`magic-field.tsx`](frontend/src/components/magic-field.tsx), and it stays off with reduced motion. The giant name in the footer is their `TechText`, kept as published.

**Cookies.** Usage statistics are downloaded only after a yes, and a no weighs the same. The answer lives in one first-party cookie for six months ([`consent.ts`](frontend/src/lib/consent.ts)).

**The pictures.** [`frontend/art/render.py`](frontend/art/render.py) models and lights the eggs, the nest and the alarm clock with Blender's Python module. Run it again for another size, or another dawn.

<img src="frontend/public/landing/clock.webp" alt="Alarm clock with a rooster comb" width="24%"> <img src="frontend/public/landing/nest.webp" alt="Nest with a golden egg" width="24%"> <img src="frontend/public/landing/chat.webp" alt="Two chat bubbles with golden eggs as dots" width="24%"> <img src="frontend/public/landing/quote.webp" alt="Stack of paper with a golden seal" width="24%">

## Night · Who guards the door

| Threat | Guard |
|---|---|
| One company reading another | Row-level security, forced on [31 tables](docs/UML.md#10-the-fence-which-tables-the-database-guards) |
| Stolen session | httpOnly cookies, CSRF token. A refresh token used twice closes every session |
| Stolen password | TOTP second factor with encrypted secrets and backup codes |
| Guessing | Limits on login, sign-up, reset and AI. An unknown e-mail gets the same answer, after the same work |
| Leaked API key | Only a hash is stored; keys have scopes and can be revoked |
| Fake webhooks | HMAC signatures, both ways |
| "Who did that?" | An audit line in the same transaction as the change |

Found a hole in the fence? Write to [kallebesiqueira@gmail.com](mailto:kallebesiqueira@gmail.com) before opening an issue.

---

[AGPL-3.0-or-later](LICENSE). Use it, change it, host it. If you run a changed version as a service, publish your changes. A commercial licence is available.

Made by **[Kallebe Gallo](https://github.com/kallebesiqueira-dev)**, full-stack AI engineer and co-founder of [CTRL Agency](https://ctrlagency.dev) · [LinkedIn](https://www.linkedin.com/in/kallebe-gallo-a55b01211)
