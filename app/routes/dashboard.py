from fastapi import APIRouter

from app.schemas.dashboard import DashboardResponse
from app.services.dashboard_service import get_dashboard


router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/{session_id}", response_model=DashboardResponse)
async def dashboard(session_id: str) -> DashboardResponse:
    result = await get_dashboard(session_id)
    return DashboardResponse(**result)
