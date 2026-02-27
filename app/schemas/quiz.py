from pydantic import BaseModel, Field


class QuizQuestionResponse(BaseModel):
    session_id: str
    question_id: str
    text: str
    options: list[str]
    difficulty: str
    index: int
    total: int
    round: int
    test_type: str


class QuizSubmitRequest(BaseModel):
    session_id: str
    question_id: str
    selected_option: int = Field(ge=0)
    time_taken_ms: int = Field(gt=0)
    answer_changes: int = Field(ge=0, default=0)
    round: int = Field(ge=1, le=3)
    test_type: str


class QuizSubmitResponse(BaseModel):
    correct: bool
    next_difficulty: str
    quiz_complete: bool
    round_complete: bool
    all_rounds_complete: bool
    current_round: int
    next_round: int | None
    logical_score: float
    speed_score: float
    consistency_score: float
    performance: dict
