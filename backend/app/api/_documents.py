"""The two ways an endpoint hands out a PDF of a quote, contract or deal."""

from __future__ import annotations

import asyncio
import re
import unicodedata
import uuid
from typing import Any

from fastapi import Response

from app.pdf.document import render_document
from app.redis_client import redis_backed
from app.worker.queue import enqueue

# OpenAPI: the GET answers with the file itself, not with JSON.
PDF_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {
        "content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}},
        "description": "The PDF file",
    }
}


async def queue_pdf(kind: str, entity_id: uuid.UUID, org_id: uuid.UUID) -> dict[str, Any]:
    """Queue the worker's render, which ends as an attachment of the entity.

    Without a worker nothing would ever pick the job up, so the answer
    points at the GET endpoint that draws the same document right away.
    """
    if not redis_backed():
        return {"queued": False, "download_url": f"/api/{kind}s/{entity_id}/pdf"}
    job = await enqueue(
        f"generate_{kind}_pdf",
        str(entity_id),
        str(org_id),
        dedupe_key=f"{kind}_pdf:{entity_id}",
        dedupe_ttl_seconds=300,
    )
    if job is None:
        return {"queued": False, "dedupe": True}
    return {"queued": True, "job_id": job.job_id}


async def pdf_response(kind: str, ctx: dict[str, Any], locale: str) -> Response:
    pdf = await asyncio.to_thread(render_document, kind, ctx, locale)
    name = ctx.get("number") or ctx["deal_title"]
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^A-Za-z0-9]+", "-", ascii_name).strip("-")[:60] or kind
    return Response(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{slug}.pdf"',
            "Cache-Control": "private, no-store",
        },
    )
