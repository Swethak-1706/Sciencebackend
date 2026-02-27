from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException

from app.database import performance_collection, sessions_collection
from app.utils.scoring import clamp, safe_percent

# Load scenario questions from JSON
def _load_scenario_questions() -> list[dict]:
    questions_file = Path(__file__).parent.parent / "data" / "scenario_questions.json"
    with open(questions_file, "r") as f:
        return json.load(f)

SCENARIO_QUESTIONS = _load_scenario_questions()
QUESTION_BY_ID = {q["id"]: q for q in SCENARIO_QUESTIONS}
SETS_AVAILABLE = set(q.get("set") for q in SCENARIO_QUESTIONS if q.get("set"))


def select_scenario_questions() -> list[dict]:
    """Select all questions from one random scenario set"""
    if not SCENARIO_QUESTIONS:
        return []
    set_num = random.choice(list(SETS_AVAILABLE))
    selected = [q for q in SCENARIO_QUESTIONS if q.get("set") == set_num]
    random.shuffle(selected)
    return selected


def get_scenario_question_by_id(question_id: str) -> dict | None:
    """Fetch a single scenario question by ID"""
    return QUESTION_BY_ID.get(question_id)




async def start_scenario(session_id: str) -> dict:
    """Load next scenario question for the user"""
    user = await sessions_collection.find_one({"session_id": session_id})
    if not user:
        raise HTTPException(status_code=404, detail="Session not found")

    scenario_state = user.get("scenario_state", {})
    
    # If this is the first time, question_order might not be set yet
    if not scenario_state.get("question_order"):
        raise HTTPException(status_code=400, detail="Scenario questions not initialized")
    
    question_index = scenario_state.get("question_index", 0)
    question_order = scenario_state.get("question_order", [])
    total_questions = len(question_order)
    
    if question_index >= total_questions:
        raise HTTPException(status_code=400, detail="All scenario questions completed")
    
    current_question_id = question_order[question_index]
    question = get_scenario_question_by_id(current_question_id)
    
    if not question:
        raise HTTPException(status_code=404, detail="Scenario question not found")
    
    # Store current question in session
    await sessions_collection.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "scenario_state.current_question_id": current_question_id,
                "scenario_state.current_question": question,
            }
        },
    )
    
    return {
        "session_id": session_id,
        "question_id": question["id"],
        "text": question["text"],
        "options": question["options"],
        "index": question_index + 1,
        "total": total_questions,
        "category": question.get("category", ""),
    }


async def submit_scenario_answer(payload: dict) -> dict:
    """Process scenario question submission"""
    session_id = payload["session_id"]
    question_id = payload["question_id"]
    selected_option = payload.get("selected_option")
    time_taken_ms = payload.get("time_taken_ms", 0)
    
    user = await sessions_collection.find_one({"session_id": session_id})
    perf = await performance_collection.find_one({"session_id": session_id})
    
    if not user or not perf:
        raise HTTPException(status_code=404, detail="Session not found")
    
    question = get_scenario_question_by_id(question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Scenario question not found")
    
    # Check if answer is correct
    is_correct = selected_option == question["correct_option"]
    
    scenario_state = user.get("scenario_state", {})
    question_index = scenario_state.get("question_index", 0)
    question_order = scenario_state.get("question_order", [])
    total_questions = len(question_order)
    
    # Record attempt
    decisions = perf["scenario"]["decisions"]
    decisions.append({
        "question_id": question_id,
        "category": question.get("category", ""),
        "selected_option": selected_option,
        "correct_option": question["correct_option"],
        "is_correct": is_correct,
        "time_taken_ms": time_taken_ms,
    })
    
    # Calculate accuracy
    correct_count = sum(1 for d in decisions if d["is_correct"])
    accuracy = (correct_count / len(decisions)) * 100 if decisions else 0
    avg_time = sum(d["time_taken_ms"] for d in decisions) / len(decisions) if decisions else 0
    
    # Calculate scenario scores
    decision_confidence = clamp(safe_percent(len(decisions), total_questions) * 0.95 + 5)
    strategic_ability = clamp(accuracy * 0.8 + 20)
    emotional_intelligence = clamp(accuracy * 0.75 + 25)
    leadership_index = clamp(accuracy * 0.7 + 30)
    risk_pattern = "Balanced Thinker"
    
    # Move to next question
    question_index += 1
    complete = question_index >= total_questions
    
    await sessions_collection.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "scenario_state.question_index": question_index,
                "scenario_state.current_question": None,
                "scenario_state.current_question_id": None,
                "scenario_state.complete": complete,
            }
        },
    )
    
    await performance_collection.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "scenario.decisions": decisions,
                "scenario.accuracy": round(accuracy, 2),
                "scenario.reaction_time_avg_ms": round(avg_time, 2),
                "scenario.leadership_index": round(leadership_index, 2),
                "scenario.strategic_ability": round(strategic_ability, 2),
                "scenario.emotional_intelligence": round(emotional_intelligence, 2),
                "scenario.decision_confidence": round(decision_confidence, 2),
                "scenario.risk_pattern": risk_pattern,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    
    return {
        "correct": is_correct,
        "scenario_complete": complete,
        "accuracy": round(accuracy, 2),
        "questions_remaining": total_questions - question_index,
    }


    await users_collection.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "scenario_state.current_step_id": next_step,
                "scenario_state.complete": complete,
            }
        },
    )

    if complete:
        return {
            "complete": True,
            "next_step_id": None,
            "prompt": None,
            "choices": [],
            "leadership_index": round(leadership_index, 2),
            "risk_pattern": risk_pattern,
            "strategic_ability": round(strategic_ability, 2),
            "emotional_intelligence": round(emotional_intelligence, 2),
            "decision_confidence": round(decision_confidence, 2),
        }

    next_node = SCENARIO_TREE[next_step]
    return {
        "complete": False,
        "next_step_id": next_step,
        "prompt": next_node["prompt"],
        "choices": next_node["choices"],
        "leadership_index": round(leadership_index, 2),
        "risk_pattern": risk_pattern,
        "strategic_ability": round(strategic_ability, 2),
        "emotional_intelligence": round(emotional_intelligence, 2),
        "decision_confidence": round(decision_confidence, 2),
    }
