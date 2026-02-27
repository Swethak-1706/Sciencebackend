from pydantic import BaseModel, Field


class SaveSurvivalResultRequest(BaseModel):
    stability_avg: float = Field(ge=0, le=100)
    trust_avg: float = Field(ge=0, le=100)
    survival_time: float = Field(ge=0, le=120)
    final_score: float = Field(ge=0)
    session_id: str | None = None


class SaveSurvivalResultResponse(BaseModel):
    status: str
    user_id: str
    final_score: float
