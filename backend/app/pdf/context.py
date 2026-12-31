"""What a generated document says, read once for every renderer.

The worker's HTML templates and the in-process renderer (`document.py`)
print the same facts, so the queries live here. Dates stay `date` objects:
Jinja prints them in ISO form, `document.py` in the reader's format.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Contract, Customer, Deal, Organization, Quote, User


async def _parties(
    db: AsyncSession,
    organization_id: uuid.UUID,
    customer_id: uuid.UUID | None,
    owner_id: uuid.UUID | None,
) -> dict[str, Any]:
    org_name = (
        await db.execute(select(Organization.name).where(Organization.id == organization_id))
    ).scalar_one_or_none()

    customer_name = None
    if customer_id is not None:
        customer = (
            await db.execute(
                select(Customer.first_name, Customer.last_name, Customer.company).where(
                    Customer.id == customer_id
                )
            )
        ).first()
        if customer is not None:
            full = f"{customer.first_name} {customer.last_name}".strip()
            customer_name = f"{full} ({customer.company})" if customer.company else full

    owner_name = None
    if owner_id is not None:
        owner_name = (
            await db.execute(select(User.full_name).where(User.id == owner_id))
        ).scalar_one_or_none()

    return {
        "org_name": org_name or "CRM Gallo",
        "customer_name": customer_name,
        "owner_name": owner_name,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
    }


async def quote_context(db: AsyncSession, quote: Quote) -> dict[str, Any]:
    """`quote.line_items` must already be loaded (async has no lazy load)."""
    return {
        **await _parties(db, quote.organization_id, quote.customer_id, quote.owner_id),
        "number": quote.number,
        "version": quote.version,
        "status": quote.status.value,
        "title": quote.title,
        "currency": quote.currency.value,
        "valid_until": quote.valid_until,
        "created_at": quote.created_at.date(),
        "notes": quote.notes,
        "subtotal": quote.subtotal,
        "tax_rate": quote.tax_rate,
        "tax_amount": quote.tax_amount,
        "total": quote.total,
        "line_items": [
            {
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "line_total": item.line_total,
            }
            for item in quote.line_items
        ],
    }


async def contract_context(db: AsyncSession, contract: Contract) -> dict[str, Any]:
    return {
        **await _parties(db, contract.organization_id, contract.customer_id, contract.owner_id),
        "number": contract.number,
        "version": contract.version,
        "status": contract.status.value,
        "title": contract.title,
        "currency": contract.currency.value,
        "value": contract.value,
        "effective_date": contract.effective_date,
        "end_date": contract.end_date,
        "auto_renew": contract.auto_renew,
        "renewal_term_months": contract.renewal_term_months,
        "created_at": contract.created_at.date(),
        "body": contract.body,
        "notes": contract.notes,
    }


async def deal_context(db: AsyncSession, deal: Deal) -> dict[str, Any]:
    return {
        **await _parties(db, deal.organization_id, deal.customer_id, deal.owner_id),
        "deal_title": deal.title,
        "value": deal.value,
        "currency": deal.currency.value,
        "stage": deal.stage.value,
        "expected_close_date": deal.expected_close_date,
        "created_at": deal.created_at.date(),
        "description": deal.notes,
    }
