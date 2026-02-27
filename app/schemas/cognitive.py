from typing import Literal

from pydantic import BaseModel, Field


class PatternResponseItem(BaseModel):
    item_index: int = Field(gt=0)
    selected_rule: str = Field(min_length=1)
    expected_rule: str = Field(min_length=1)
    reaction_time_ms: int = Field(gt=0)
    answered_at_ms: int = Field(ge=0)


class PatternRequest(BaseModel):
    session_id: str
    sequence_length: int = Field(gt=0)
    rule_switch_at: int = Field(gt=0)
    switch_at_ms: int = Field(ge=0)
    responses: list[PatternResponseItem] = Field(min_length=1)


class DistractionRequest(BaseModel):
    session_id: str
    correct_clicks: int = Field(ge=0)
    incorrect_clicks: int = Field(ge=0)
    reaction_delays_ms: list[int] = Field(min_length=1)


class MemoryRequest(BaseModel):
    session_id: str
    original_sequence: list[str] = Field(min_length=1)
    recalled_sequence: list[str] = Field(default_factory=list)
    recall_time_ms: int = Field(gt=0)


class SpeedAccuracyRequest(BaseModel):
    session_id: str
    total_questions: int = Field(gt=0)
    correct_answers: int = Field(ge=0)
    average_response_time: int = Field(gt=0)


class CognitiveResponse(BaseModel):
    session_id: str
    test_type: Literal["pattern", "memory", "distraction", "speed_accuracy"]
    raw_metrics: dict[str, float | int]
    cognitive_scores: dict[str, float]
    summary: str
