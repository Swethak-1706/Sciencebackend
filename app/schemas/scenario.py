from pydantic import BaseModel, Field


class ScenarioStartResponse(BaseModel):
    session_id: str
    question_id: str
    text: str
    options: list[str]
    index: int
    total: int
    category: str


class ScenarioAnswerRequest(BaseModel):
    session_id: str
    question_id: str
    selected_option: int = Field(ge=0, le=3)
    time_taken_ms: int = Field(gt=0)


class ScenarioAnswerResponse(BaseModel):
    correct: bool
    scenario_complete: bool
    accuracy: float
    questions_remaining: int
