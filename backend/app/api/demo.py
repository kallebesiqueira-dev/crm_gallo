"""Public entry to the demo. See `app.demo` for what it creates."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app import demo
from app.api.auth import start_session
from app.database import get_db
from app.rate_limit import limiter
from app.schemas import AuthResponse, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

_LOCALES = {"en", "de", "fr", "it", "rm", "pt", "es"}


class DemoRequest(BaseModel):
    locale: str = "en"


@router.post("/demo", response_model=AuthResponse)
@limiter.limit("20/minute")
async def open_demo(
    request: Request,
    response: Response,
    payload: DemoRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """Create a private sample workspace and sign the visitor in to it."""
    if not demo.demo_open():
        raise HTTPException(status_code=404, detail="Not found")
    await demo.purge_old(db)
    locale = payload.locale if payload.locale in _LOCALES else "en"
    user = await demo.create_workspace(db, locale)
    token = await start_session(request, response, user)
    return AuthResponse(user=UserOut.model_validate(user), token=token)
