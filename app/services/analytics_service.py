from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException

from app.database import performance_collection
from app.utils.scoring import clamp, performance_band


async def compute_analytics(session_id: str) -> dict:
    perf = await performance_collection.find_one({"session_id": session_id})
    if not perf:
        raise HTTPException(status_code=404, detail="Session not found")

    quiz_score = perf["quiz"].get("logical_score", 0.0)
    strategic_score = perf["scenario"].get("strategic_ability", 0.0)
    focus_score = perf["cognitive"].get("focus_index", 0.0)
    adaptability_score = perf["cognitive"].get("adaptability_score", 0.0)
    stability_score = perf["cognitive"].get("mental_stability", 0.0)

    overall_score = clamp(
        (0.30 * quiz_score)
        + (0.25 * strategic_score)
        + (0.20 * focus_score)
        + (0.15 * adaptability_score)
        + (0.10 * stability_score)
    )

    learning_trend = [
        {
            "attempt": index + 1,
            "accuracy": 100.0 if attempt["correct"] else 0.0,
            "reaction_time": attempt["time_taken_ms"],
        }
        for index, attempt in enumerate(perf["quiz"].get("attempts", []))
    ]

    analytics = {
        "overall_score": round(overall_score, 2),
        "performance_trend": performance_band(overall_score),
        "stress_pattern": "stable" if stability_score >= 65 else "variable",
        "improvement_curve": "positive" if len(learning_trend) > 1 and learning_trend[-1]["accuracy"] >= learning_trend[0]["accuracy"] else "mixed",
        "learning_trend": learning_trend,
    }

    await performance_collection.update_one(
        {"session_id": session_id},
        {"$set": {"analytics": analytics, "updated_at": datetime.now(timezone.utc)}},
    )
    return analytics
