from fastapi import APIRouter, Query

from app.schemas.scenario import ScenarioStartResponse, ScenarioAnswerRequest, ScenarioAnswerResponse
from app.services.scenario_service import start_scenario, submit_scenario_answer


router = APIRouter(prefix="/scenario", tags=["scenario"])


@router.get("/question", response_model=ScenarioStartResponse)
async def get_scenario_question(session_id: str = Query(...)) -> ScenarioStartResponse:
    result = await start_scenario(session_id)
    return ScenarioStartResponse(**result)


@router.post("/submit", response_model=ScenarioAnswerResponse)
async def submit_scenario_decision(payload: ScenarioAnswerRequest) -> ScenarioAnswerResponse:
    result = await submit_scenario_answer(payload.model_dump())
    return ScenarioAnswerResponse(**result)
