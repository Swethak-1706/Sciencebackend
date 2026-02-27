from __future__ import annotations

from fastapi import HTTPException

from app.database import performance_collection, sessions_collection, survival_results_collection
from app.services.career_service import recommend_careers
from app.services.profiling_service import build_profile
from app.utils.scoring import clamp


def _build_learning_trend(quiz: dict) -> list[dict]:
    attempts = quiz.get("attempts", [])
    return [
        {
            "attempt": index + 1,
            "accuracy": 100.0 if attempt.get("correct") else 0.0,
            "reaction_time": attempt.get("time_taken_ms", 0),
        }
        for index, attempt in enumerate(attempts)
    ]


def _compute_overall_score(quiz: dict, scenario: dict, cognitive: dict) -> tuple[float, dict, str]:
    quiz_score = float(quiz.get("logical_score", 0.0))
    strategic_score = float(scenario.get("strategic_ability", 0.0))
    focus_score = float(cognitive.get("focus_index", 0.0))
    adaptability_score = float(cognitive.get("adaptability_score", 0.0))
    stability_score = float(cognitive.get("mental_stability", 0.0))

    weighted_components = {
        "quiz_component": round(0.30 * quiz_score, 2),
        "strategic_component": round(0.25 * strategic_score, 2),
        "focus_component": round(0.20 * focus_score, 2),
        "adaptability_component": round(0.15 * adaptability_score, 2),
        "stability_component": round(0.10 * stability_score, 2),
    }

    overall_score = clamp(sum(weighted_components.values()))

    explanation = (
        "overall_score = (0.30 × quiz_score) + (0.25 × strategic_score) + "
        "(0.20 × focus_score) + (0.15 × adaptability_score) + (0.10 × stability_score)"
    )

    calculation_details = {
        "inputs": {
            "quiz_score": round(quiz_score, 2),
            "strategic_score": round(strategic_score, 2),
            "focus_score": round(focus_score, 2),
            "adaptability_score": round(adaptability_score, 2),
            "stability_score": round(stability_score, 2),
        },
        "weights": {
            "quiz_score": 0.30,
            "strategic_score": 0.25,
            "focus_score": 0.20,
            "adaptability_score": 0.15,
            "stability_score": 0.10,
        },
        "weighted_components": weighted_components,
        "formula": explanation,
    }

    return round(overall_score, 2), calculation_details, explanation


async def get_dashboard(session_id: str) -> dict:
    perf = await performance_collection.find_one({"session_id": session_id})
    if not perf:
        raise HTTPException(status_code=404, detail="Session not found")
    session = await sessions_collection.find_one({"session_id": session_id}) or {}

    profile = await build_profile(session_id)
    careers = await recommend_careers(session_id)
    perf = await performance_collection.find_one({"session_id": session_id}) or {}

    quiz_data = perf.get("quiz", {})
    scenario_data = perf.get("scenario", {})
    cognitive_data = perf.get("cognitive", {})

    # Extract round-based quiz data
    rounds = quiz_data.get("rounds", {})
    attempts = quiz_data.get("attempts", [])
    
    # Calculate aggregated stats from all rounds
    total_attempts = len(attempts)
    total_correct = sum(1 for a in attempts if a.get("correct", False))
    overall_accuracy = (total_correct / total_attempts * 100) if total_attempts > 0 else 0
    
    # Get average reaction time - check multiple possible field names
    avg_time = quiz_data.get("reaction_time_avg_ms", 0) or quiz_data.get("avg_time_ms", 0)
    if not avg_time and attempts:
        avg_time = sum(a.get("time_taken_ms", 0) for a in attempts) / len(attempts)
    
    # Get best time - check multiple sources
    best_time = quiz_data.get("best_time_ms", 0)
    if not best_time and attempts:
        times = [a.get("time_taken_ms", 0) for a in attempts if a.get("time_taken_ms", 0) > 0]
        best_time = min(times) if times else 0
    
    # Calculate completion rate (100% if all 18 questions answered)
    completion_rate = (total_attempts / 18 * 100) if total_attempts > 0 else 0
    
    # Time per question for graphing
    question_times = [{"question": f"Q{i+1}", "time": a.get("time_taken_ms", 0) / 1000, "correct": a.get("correct", False)} 
                     for i, a in enumerate(attempts)]
    
    # Skill scores (aggregated from quiz performance)
    logical_score = quiz_data.get("logical_score", 0)
    speed_score = quiz_data.get("speed_score", 0)
    consistency_score = quiz_data.get("consistency_score", 0)
    
    # Additional skill calculations
    focus_score = min(100, speed_score + consistency_score / 2)
    strategic_score = scenario_data.get("strategic_ability", 0) or logical_score * 0.8
    decision_score = scenario_data.get("decision_confidence", 0) or consistency_score
    adaptability_score = cognitive_data.get("adaptability_score", 0) or (logical_score + speed_score) / 2

    overall_score, calculation_details, calculation_explanation = _compute_overall_score(
        quiz_data,
        scenario_data,
        cognitive_data,
    )
    learning_trend = _build_learning_trend(quiz_data)
    risk_pattern = scenario_data.get("risk_pattern", "Balanced Thinker")

    pattern_test = cognitive_data.get("pattern_switching", {})
    memory_test = cognitive_data.get("memory_recall", {})
    distraction_test = cognitive_data.get("distraction", {})
    speed_test = cognitive_data.get("speed_accuracy", {})

    focus_index = clamp((pattern_test.get("cognitive_score", 0) + distraction_test.get("cognitive_score", 0)) / 2) if (pattern_test or distraction_test) else focus_score
    adaptability_score_cognitive = clamp(pattern_test.get("cognitive_score", 0)) if pattern_test else adaptability_score
    cognitive_flexibility = clamp(memory_test.get("cognitive_score", 0)) if memory_test else logical_score * 0.7
    mental_stability = clamp(speed_test.get("cognitive_score", 0)) if speed_test else consistency_score

    survival_doc = await survival_results_collection.find_one(
        {"session_id": session_id},
        sort=[("created_at", -1)],
    )
    if not survival_doc and session.get("user_id"):
        survival_doc = await survival_results_collection.find_one(
            {"user_id": session.get("user_id")},
            sort=[("created_at", -1)],
        )

    survival_result = None
    if survival_doc:
        survival_result = {
            "final_score": round(float(survival_doc.get("final_score", 0.0)), 2),
            "stability_avg": round(float(survival_doc.get("stability_avg", 0.0)), 2),
            "trust_avg": round(float(survival_doc.get("trust_avg", 0.0)), 2),
            "survival_time": round(float(survival_doc.get("survival_time", 0.0)), 2),
        }

    return {
        "participant_name": session.get("name", ""),
        "overall_score": overall_score,
        "calculation_details": calculation_details,
        "calculation_explanation": calculation_explanation,
        # Quiz Results Summary (for final dashboard display)
        "quiz_summary": {
            "total_questions": 18,
            "correct_answers": total_correct,
            "accuracy": round(overall_accuracy, 2),
            "avg_time_ms": round(avg_time, 2),
            "best_time_ms": round(best_time, 2),
            "completion_rate": round(completion_rate, 2),
            "question_times": question_times,
            "rounds": {
                "round_1": rounds.get("round_1", {}),
                "round_2": rounds.get("round_2", {}),
                "round_3": rounds.get("round_3", {}),
            },
            "all_rounds_complete": quiz_data.get("all_rounds_complete", False),
        },
        # Skill Scores for visualization
        "skill_scores": {
            "logical_thinking": round(logical_score, 2),
            "focus_attention": round(focus_index, 2),
            "strategic_thinking": round(strategic_score, 2),
            "decision_making": round(decision_score, 2),
            "adaptability": round(adaptability_score_cognitive, 2),
            "leadership": round(scenario_data.get("leadership_index", logical_score * 0.6), 2),
        },
        "intelligence_profile": profile,
        "learning_trend": learning_trend,
        "risk_pattern": risk_pattern,
        "leadership_summary": {
            "leadership_index": round(scenario_data.get("leadership_index", 0.0), 2),
            "strategic_ability": round(scenario_data.get("strategic_ability", 0.0), 2),
            "decision_confidence": round(scenario_data.get("decision_confidence", 0.0), 2),
            "emotional_intelligence": round(scenario_data.get("emotional_intelligence", 0.0), 2),
        },
        "cognitive_scores": {
            "focus_index": round(focus_index, 2),
            "adaptability_score": round(adaptability_score_cognitive, 2),
            "cognitive_flexibility": round(cognitive_flexibility, 2),
            "mental_stability": round(mental_stability, 2),
        },
        "test_results": {
            "pattern_switching": pattern_test.get("summary", "Pattern recognition test completed"),
            "memory_recall": memory_test.get("summary", "Memory test completed"),
            "distraction": distraction_test.get("summary", "Focus test completed"),
            "speed_accuracy": speed_test.get("summary", "Speed test completed"),
        },
        "career_recommendations": careers,
        "survival_result": survival_result,
    }
