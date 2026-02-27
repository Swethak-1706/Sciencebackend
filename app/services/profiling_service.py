from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException

from app.database import performance_collection


async def build_profile(session_id: str) -> dict:
    perf = await performance_collection.find_one({"session_id": session_id})
    if not perf:
        raise HTTPException(status_code=404, detail="Session not found")

    profile = {
        "logical_intelligence": perf["quiz"].get("logical_score", 0.0),
        "strategic_intelligence": perf["scenario"].get("strategic_ability", 0.0),
        "focus_index": perf["cognitive"].get("focus_index", 0.0),
        "adaptability_level": perf["cognitive"].get("adaptability_score", 0.0),
        "leadership_index": perf["scenario"].get("leadership_index", 0.0),
        "emotional_intelligence": perf["scenario"].get("emotional_intelligence", 0.0),
        "risk_personality_type": perf["scenario"].get("risk_pattern", "Balanced Thinker"),
        "reasoning": _reasoning_text(perf),
    }

    await performance_collection.update_one(
        {"session_id": session_id},
        {"$set": {"profile": profile, "updated_at": datetime.now(timezone.utc)}},
    )
    return profile


def _reasoning_text(perf: dict) -> str:
    logical = perf["quiz"].get("logical_score", 0.0)
    strategic = perf["scenario"].get("strategic_ability", 0.0)
    focus = perf["cognitive"].get("focus_index", 0.0)
    risk = perf["scenario"].get("risk_pattern", "Balanced Thinker")

    return (
        f"Profile indicates logical strength at {logical:.1f}, strategic capability at {strategic:.1f}, "
        f"and focus at {focus:.1f}. Decision behavior aligns with a {risk} profile."
    )
