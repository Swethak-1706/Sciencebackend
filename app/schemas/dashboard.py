from pydantic import BaseModel


class CareerRecommendation(BaseModel):
    domain: str
    matching_traits: list[str]
    explanation: str


class SurvivalResult(BaseModel):
    final_score: float
    stability_avg: float
    trust_avg: float
    survival_time: float


class DashboardResponse(BaseModel):
    participant_name: str = ""
    overall_score: float
    calculation_details: dict
    calculation_explanation: str
    intelligence_profile: dict
    learning_trend: list[dict]
    risk_pattern: str
    leadership_summary: dict
    cognitive_scores: dict
    career_recommendations: list[CareerRecommendation]
    survival_result: SurvivalResult | None = None
