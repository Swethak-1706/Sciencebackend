from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException

from app.database import performance_collection


def _score_domains(perf: dict) -> list[dict]:
    logical = perf["quiz"].get("logical_score", 0.0)
    strategic = perf["scenario"].get("strategic_ability", 0.0)
    leadership = perf["scenario"].get("leadership_index", 0.0)
    emotional = perf["scenario"].get("emotional_intelligence", 0.0)
    focus = perf["cognitive"].get("focus_index", 0.0)
    adaptability = perf["cognitive"].get("adaptability_score", 0.0)
    risk = perf["scenario"].get("risk_pattern", "Balanced Thinker")

    domain_scores = [
        ("Engineering", logical * 0.45 + focus * 0.35 + adaptability * 0.2, ["Analytical thinking", "Focus", "Problem solving"]),
        ("Entrepreneurship", strategic * 0.35 + leadership * 0.3 + adaptability * 0.25 + emotional * 0.1, ["Strategic planning", "Leadership", "Adaptability"]),
        ("Law", logical * 0.35 + emotional * 0.35 + focus * 0.3, ["Reasoning", "Communication empathy", "Attention to detail"]),
        ("Management", strategic * 0.4 + leadership * 0.35 + emotional * 0.25, ["Leadership", "Decision making", "People awareness"]),
        ("Research", logical * 0.4 + focus * 0.4 + adaptability * 0.2, ["Curiosity", "Concentration", "Analytical depth"]),
        ("Design", adaptability * 0.35 + emotional * 0.35 + strategic * 0.3, ["Creativity", "Empathy", "Systems thinking"]),
    ]

    if strategic > 75 and risk == "Balanced Thinker":
        domain_scores = [
            ("Management", 999.0, ["Strategic planning", "Balanced decisions", "Leadership"]),
            *domain_scores,
        ]

    ranked = sorted(domain_scores, key=lambda item: item[1], reverse=True)
    top_three = ranked[:3]

    recommendations = []
    for domain, score, traits in top_three:
        recommendations.append(
            {
                "domain": domain,
                "matching_traits": traits,
                "explanation": f"{domain} aligns with your current composite fit score of {score:.1f} based on behavioral and cognitive traits.",
            }
        )
    return recommendations


async def recommend_careers(session_id: str) -> list[dict]:
    perf = await performance_collection.find_one({"session_id": session_id})
    if not perf:
        raise HTTPException(status_code=404, detail="Session not found")

    recommendations = _score_domains(perf)

    await performance_collection.update_one(
        {"session_id": session_id},
        {"$set": {"career_recommendations": recommendations, "updated_at": datetime.now(timezone.utc)}},
    )
    return recommendations
