from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.auth import verify_and_extract_user_id
from app.database import survival_results_collection
from app.schemas.survival import SaveSurvivalResultRequest, SaveSurvivalResultResponse


router = APIRouter(prefix="/api", tags=["survival"])


@router.post("/save-survival-result", response_model=SaveSurvivalResultResponse)
async def save_survival_result(
    payload: SaveSurvivalResultRequest,
    user_id: str = Depends(verify_and_extract_user_id),
) -> SaveSurvivalResultResponse:
    doc = {
        "user_id": user_id,
        "session_id": payload.session_id,
        "stability_avg": round(payload.stability_avg, 2),
        "trust_avg": round(payload.trust_avg, 2),
        "survival_time": round(payload.survival_time, 2),
        "final_score": round(payload.final_score, 2),
        "created_at": datetime.now(timezone.utc),
    }

    await survival_results_collection.insert_one(doc)

    return SaveSurvivalResultResponse(
        status="saved",
        user_id=user_id,
        final_score=doc["final_score"],
    )
