import json
import logging
import re
from datetime import UTC, datetime

from app.models import Lead, LeadStage
from app.services.llm import TEMP_DETERMINISTIC, LLMError, chat_completion, is_configured

logger = logging.getLogger(__name__)

_SCORING_SYSTEM = (
    "You are an expert B2B sales analyst. Respond with ONLY a single JSON object — "
    "no preamble, no code fences, no commentary. Schema:\n"
    '{"score": <int 0-100>, "priority": "low"|"medium"|"high", '
    '"next_action": "<one concrete next step, <=120 chars>", '
    '"conversion_probability": <float 0.0-1.0>, '
    '"risk_analysis": "<2-3 sentences on key risks or blockers>"}'
)


def _serialize_lead(lead: Lead) -> dict:
    return {
        "company": lead.company,
        "industry": lead.industry,
        "country": lead.country,
        "company_size": lead.company_size,
        # `budget` is a Numeric column → Decimal, which `json.dumps` can't
        # serialize. Coerce to float so the prompt carries a plain number
        # (and scoring doesn't crash with TypeError). See `default=str` below
        # as a backstop for any other non-JSON type that creeps in.
        "budget": float(lead.budget) if lead.budget is not None else None,
        "source": lead.source,
        "stage": lead.stage.value,
        "notes": lead.notes,
    }


# What the score says when no model answers: the next step, then what is
# missing from the record. Romansh readers get German.
_TEXTS = {
    "en": {
        "reach": "Find an email address or a phone number to reach this lead.",
        "qualify": "Write to confirm the need, the budget and the timing.",
        "close": "Call to settle the open points of the proposal.",
        "missing": "Still unknown: {gaps}. Ask before you invest more time.",
        "complete": "The record is complete. Confirm who decides and by when.",
        "contact": "contact details",
        "budget": "budget",
        "size": "company size",
        "notes": "the need itself (no notes)",
    },
    "pt": {
        "reach": "Encontre um e-mail ou telefone para falar com este lead.",
        "qualify": "Escreva para confirmar a necessidade, o orçamento e o prazo.",
        "close": "Ligue para resolver os pontos em aberto da proposta.",
        "missing": "Ainda não se sabe: {gaps}. Pergunte antes de investir mais tempo.",
        "complete": "O cadastro está completo. Confirme quem decide e até quando.",
        "contact": "dados de contato",
        "budget": "orçamento",
        "size": "tamanho da empresa",
        "notes": "a necessidade (sem notas)",
    },
    "it": {
        "reach": "Trova un'e-mail o un telefono per contattare questo lead.",
        "qualify": "Scrivi per confermare esigenza, budget e tempi.",
        "close": "Chiama per chiarire i punti aperti della proposta.",
        "missing": "Non si conosce ancora: {gaps}. Chiedi prima di investire altro tempo.",
        "complete": "La scheda è completa. Conferma chi decide ed entro quando.",
        "contact": "recapiti",
        "budget": "budget",
        "size": "dimensione dell'azienda",
        "notes": "l'esigenza (nessuna nota)",
    },
    "es": {
        "reach": "Busca un correo o un teléfono para contactar con este lead.",
        "qualify": "Escribe para confirmar la necesidad, el presupuesto y el plazo.",
        "close": "Llama para resolver los puntos abiertos de la propuesta.",
        "missing": "Aún no se sabe: {gaps}. Pregunta antes de invertir más tiempo.",
        "complete": "La ficha está completa. Confirma quién decide y para cuándo.",
        "contact": "datos de contacto",
        "budget": "presupuesto",
        "size": "tamaño de la empresa",
        "notes": "la necesidad (sin notas)",
    },
    "fr": {
        "reach": "Trouvez un e-mail ou un téléphone pour joindre ce lead.",
        "qualify": "Écrivez pour confirmer le besoin, le budget et le délai.",
        "close": "Appelez pour régler les points ouverts de la proposition.",
        "missing": "Encore inconnu : {gaps}. Demandez avant d'investir plus de temps.",
        "complete": "La fiche est complète. Confirmez qui décide et pour quand.",
        "contact": "coordonnées",
        "budget": "budget",
        "size": "taille de l'entreprise",
        "notes": "le besoin (aucune note)",
    },
    "de": {
        "reach": "Eine E-Mail-Adresse oder Telefonnummer für diesen Lead finden.",
        "qualify": "Schreiben, um Bedarf, Budget und Zeitplan zu klären.",
        "close": "Anrufen, um die offenen Punkte des Angebots zu klären.",
        "missing": "Noch unbekannt: {gaps}. Vor weiterem Aufwand nachfragen.",
        "complete": "Der Datensatz ist vollständig. Klären, wer bis wann entscheidet.",
        "contact": "Kontaktdaten",
        "budget": "Budget",
        "size": "Unternehmensgrösse",
        "notes": "der Bedarf (keine Notizen)",
    },
}


def _advice(lead: Lead, locale: str) -> tuple[str, str]:
    """(next action, risk analysis) from what the record holds."""
    language = (locale or "en")[:2]
    texts = _TEXTS.get("de" if language == "rm" else language, _TEXTS["en"])
    reachable = bool(lead.email or lead.phone)
    known = {
        "contact": reachable,
        "budget": lead.budget,
        "size": lead.company_size,
        "notes": lead.notes,
    }
    gaps = [texts[key] for key, value in known.items() if not value]
    if not reachable:
        action = texts["reach"]
    elif lead.stage in (LeadStage.proposal_sent, LeadStage.negotiation):
        action = texts["close"]
    else:
        action = texts["qualify"]
    risk = texts["missing"].format(gaps=", ".join(gaps)) if gaps else texts["complete"]
    return action, risk


# How far the talk has come says more than how complete the record is.
_STAGE_POINTS = {
    LeadStage.contacted: 5,
    LeadStage.qualified: 15,
    LeadStage.proposal_sent: 20,
    LeadStage.negotiation: 25,
}


def _heuristic_score(lead: Lead, locale: str = "en") -> dict:
    score = 30
    if lead.budget:
        score += min(30, int(lead.budget / 2000))
    score += _STAGE_POINTS.get(lead.stage, 0)
    if lead.company_size:
        score += min(20, lead.company_size // 50)
    if lead.email:
        score += 5
    if lead.phone:
        score += 5
    if lead.industry:
        score += 5
    if lead.notes:
        score += 5
    score = max(0, min(100, score))
    priority = "high" if score >= 70 else "medium" if score >= 40 else "low"
    next_action, risk_analysis = _advice(lead, locale)
    return {
        "score": score,
        "priority": priority,
        "next_action": next_action,
        "conversion_probability": round(score / 100, 2),
        "risk_analysis": risk_analysis,
    }


def _parse_score_json(text: str) -> dict | None:
    # Strip markdown code fences if present
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE)
    # Try direct parse, otherwise extract first {...} block
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if not m:
            return None
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            return None


def _validate_score(data: dict) -> dict | None:
    required = {"score", "priority", "next_action", "conversion_probability", "risk_analysis"}
    if not required.issubset(data.keys()):
        return None
    try:
        data["score"] = max(0, min(100, int(data["score"])))
        data["conversion_probability"] = max(0.0, min(1.0, float(data["conversion_probability"])))
        data["priority"] = str(data["priority"]).lower()
        data["next_action"] = str(data["next_action"])[:200]
        data["risk_analysis"] = str(data["risk_analysis"])
    except (TypeError, ValueError):
        return None
    if data["priority"] not in {"low", "medium", "high"}:
        return None
    return data


async def score_lead(lead: Lead, locale: str = "en") -> dict:
    if not is_configured():
        result = _heuristic_score(lead, locale)
        result["scored_at"] = datetime.now(UTC)
        return result

    prompt = f"Lead data:\n{json.dumps(_serialize_lead(lead), default=str)}"
    try:
        text = await chat_completion(
            messages=[{"role": "user", "content": prompt}],
            system=_SCORING_SYSTEM
            + f" Write the 'next_action' and 'risk_analysis' text in the user's "
            f"language (locale code: {locale}); keep the JSON keys and the "
            f"'priority' value ('low'/'medium'/'high') in English.",
            max_tokens=512,
            temperature=TEMP_DETERMINISTIC,
        )
        parsed = _parse_score_json(text)
        validated = _validate_score(parsed) if parsed else None
        if not validated:
            logger.warning(
                "LLM scoring returned unparseable JSON, using heuristic. Raw: %s",
                text[:200],
            )
            result = _heuristic_score(lead, locale)
        else:
            result = validated
    except LLMError as e:
        logger.warning("LLM scoring failed, using heuristic: %s", e)
        result = _heuristic_score(lead, locale)

    result["scored_at"] = datetime.now(UTC)
    return result
