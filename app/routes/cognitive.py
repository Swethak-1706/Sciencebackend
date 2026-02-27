from fastapi import APIRouter, Query

from app.database import sessions_collection
from app.schemas.cognitive import (
    CognitiveResponse,
    DistractionRequest,
    MemoryRequest,
    PatternRequest,
    SpeedAccuracyRequest,
)
from app.services.cognitive_service import (
    submit_distraction,
    submit_memory,
    submit_pattern,
    submit_speed_accuracy,
)


router = APIRouter(prefix="/cognitive", tags=["cognitive"])


@router.get("/pools")
async def get_cognitive_pools(session_id: str = Query(...)):
    """Get cognitive test pools assigned to this session"""
    user = await sessions_collection.find_one({"session_id": session_id})
    if not user:
        return {"error": "Session not found"}
    
    cognitive_state = user.get("cognitive_state", {})
    pools = cognitive_state.get("pools", {})
    
    return {
        "session_id": session_id,
        "pools": pools,
        "pattern": pools.get("pattern_switching"),
        "memory": pools.get("memory_recall"),
        "distraction": pools.get("distraction"),
        "speed": pools.get("speed_accuracy"),
    }


@router.post("/pattern", response_model=CognitiveResponse)
async def cognitive_pattern(payload: PatternRequest) -> CognitiveResponse:
    result = await submit_pattern(payload.model_dump())
    return CognitiveResponse(**result)


@router.post("/distraction", response_model=CognitiveResponse)
async def cognitive_distraction(payload: DistractionRequest) -> CognitiveResponse:
    result = await submit_distraction(payload.model_dump())
    return CognitiveResponse(**result)


@router.post("/memory", response_model=CognitiveResponse)
async def cognitive_memory(payload: MemoryRequest) -> CognitiveResponse:
    result = await submit_memory(payload.model_dump())
    return CognitiveResponse(**result)


@router.post("/speed_accuracy", response_model=CognitiveResponse)
async def cognitive_speed_accuracy(payload: SpeedAccuracyRequest) -> CognitiveResponse:
    result = await submit_speed_accuracy(payload.model_dump())
    return CognitiveResponse(**result)
