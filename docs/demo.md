# The five-minute tour

A script for showing Gallo CRM to somebody. One browser window, sound off, coffee allowed.
[Back to the README](../README.md)

Open <https://gallo-crm.vercel.app/en> a minute early. A server that has been asleep needs a moment, like everybody.

| Clock | Click | Say |
|---|---|---|
| **0:00** | **Open the demo** | "No e-mail, no password. A company has just been built for us. It is called Atelier Nord, it sells lamps and glass, and in 24 hours it is gone." |
| **0:30** | *Dashboard*. Point at the big card, then at the eggs | "First thing in the morning: Window campaign, €27,500, a follow-up that is late. The eggs are the pipeline. Bigger egg, more money." |
| **1:00** | *WhatsApp* → **Elena Vogel** | "She wants the contract today." Answer her. She writes back. |
| **1:40** | *Contracts* → **Flagship Zurich** → *E-signature* → **Copy link**. Paste it in a new tab of the same browser, type a name, **Sign document** | "This is what the customer sees. No account." Back in the first tab, reload: *Signed*. |
| **2:30** | *Pipeline*. Drag **Flagship Zurich** to *Won*, then back to *Dashboard* | "€92,000." The golden egg has grown and so has the month. |
| **3:00** | *Quotes* → **Menu glassware** → **Generate PDF** | "Numbered, versioned, and on paper." |
| **3:30** | The sparkle at the top right. Ask *Which deals are at risk?* | "He has read this company's open deals and nobody else's." Needs a model, see below. |
| **4:10** | Change the language in the top bar, ask again | "Seven languages. The rooster changes with the page." |
| **4:30** | *Settings*. Try to invite somebody | "A demo cannot write to real people, and it says so." |
| **4:45** | A private window, **Open the demo** again | "Another visitor, another company. Our signed contract is not there. The database keeps them apart." |

**If you have one more minute:** *Performance* for the ranking and the goals, *Automations* for the rules, *Duplicates* for the two Nora Kellers, *Trash* for a lead that can come back.

**What is played.** The WhatsApp answers are written in advance and no message leaves the server. A signing link made in a demo opens only in the browser that made it. New automation rules are saved, but they fire only where a worker runs, and the hosted demo has none.

## Before you show it: is the demo fully awake?

Two Vercel projects, one repository. These go in the **API** project, whose root is `backend/`:

- [ ] `NEON_DATABASE_URL` and `NEON_DATABASE_URL_UNPOOLED`, written by the Neon integration. They also open the demo.
- [ ] `CRM_APP_DB_PASSWORD`, long and random: the password of the fenced role.
- [ ] `JWT_SECRET`, from `openssl rand -hex 48`, and `ENVIRONMENT=production`.
- [ ] `REDIS_URL=memory://`, which means no Redis and no worker.
- [ ] `FRONTEND_BASE_URL` and `CORS_ORIGINS`, both the address of the site. Without the first, signing links point at `localhost`.
- [ ] **The model.** Without it the rooster in the app cannot answer:

```bash
LLM_PROVIDER=openai_compat
LLM_API_KEY=your-key
```

That is all for Groq, whose address and model are the defaults. For another provider add both:

| Provider | `LLM_BASE_URL` | `LLM_MODEL` |
|---|---|---|
| Groq | `https://api.groq.com/openai/v1` | `openai/gpt-oss-120b` |
| Mistral | `https://api.mistral.ai/v1` | `mistral-small-latest` |
| Gemini | `https://generativelanguage.googleapis.com/v1beta/openai` | `gemini-2.0-flash` |

The AI has a ration: 40 actions per demo workspace, and `SHARED_AI_DAILY_LIMIT` a day (500) for all demos and the landing page chat together. Raise it before a big day.

In the **site** project, whose root is `frontend/`:

- [ ] `API_PROXY_URL`, the address of the API project.
- [ ] `NEXT_PUBLIC_API_URL` set and empty, so the browser stays on the address of the site.
- [ ] `NEXT_PUBLIC_SITE_URL`, if the address is your own.

Variables count from the next deploy, so deploy both again. A production deploy of the API also applies the migrations.

**Thirty-second check.** Open `/health` on the site: `{"status":"ok"}`. Ask the rooster on the landing page something he has no ready answer for, such as *Who is the CRM for, a bakery?* A real answer means the model is on. "I cannot think that one through right now" means it is not, or that the daily ration is spent.
