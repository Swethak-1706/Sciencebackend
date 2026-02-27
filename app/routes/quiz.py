from fastapi import APIRouter, HTTPException, Query

from app.schemas.quiz import QuizQuestionResponse, QuizSubmitRequest, QuizSubmitResponse
from app.services.quiz_service import get_next_question, submit_answer


router = APIRouter(prefix="/quiz", tags=["quiz"])


@router.get("/question", response_model=QuizQuestionResponse)
async def quiz_question(
    session_id: str = Query(..., description="Session ID"),
    round: int = Query(..., ge=1, le=3, description="Round number (1, 2, or 3)"),
    test_type: str = Query(..., description="Test type: quiz, scenario, or cognitive")
) -> QuizQuestionResponse:
    # Validate test_type
    if test_type not in ["quiz", "scenario", "cognitive"]:
        raise HTTPException(
            status_code=400,
            detail="test_type must be 'quiz', 'scenario', or 'cognitive'"
        )
    
    result = await get_next_question(session_id, round, test_type)
    return QuizQuestionResponse(**result)


@router.post("/submit", response_model=QuizSubmitResponse)
async def quiz_submit(payload: QuizSubmitRequest) -> QuizSubmitResponse:
    result = await submit_answer(payload.model_dump())
    return QuizSubmitResponse(**result)
