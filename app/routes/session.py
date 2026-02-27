from fastapi import APIRouter

from app.schemas.session import SessionStartRequest, SessionStartResponse
from app.services.session_service import start_session


router = APIRouter(prefix="/session", tags=["session"])


@router.post("/start", response_model=SessionStartResponse)
async def session_start(payload: SessionStartRequest) -> SessionStartResponse:
    session_id = await start_session(payload.name)
    return SessionStartResponse(session_id=session_id)
