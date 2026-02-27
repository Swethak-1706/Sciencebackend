from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.database import performance_collection, sessions_collection
from app.services.question_bank import select_quiz_questions
from app.services.scenario_service import select_scenario_questions
from app.services.cognitive_service import select_cognitive_pools


async def start_session(name: str) -> str:
    session_id = str(uuid4())
    now = datetime.now(timezone.utc)

    # Round 1: Select quiz questions (6 MCQ logical questions)
    selected_quiz_questions = select_quiz_questions()
    if len(selected_quiz_questions) != 6:
        raise RuntimeError("Quiz question bank must supply exactly 6 questions per session")
    quiz_question_order = [question["id"] for question in selected_quiz_questions]

    # Round 2: Select scenario questions (6 decision-making questions)
    # Note: Currently select_scenario_questions returns 3, we'll use 2 sets or extend it
    selected_scenario_questions = select_scenario_questions()
    if len(selected_scenario_questions) != 3:
        raise RuntimeError("Scenario question bank must supply exactly 3 questions per session")
    # For now, duplicate to get 6 questions (or extend scenario bank later)
    selected_scenario_questions_2 = select_scenario_questions()
    scenario_question_order = ([question["id"] for question in selected_scenario_questions] + 
                               [question["id"] for question in selected_scenario_questions_2])

    # Round 3: Select cognitive test pools (pattern, memory, attention tasks)
    cognitive_pools = select_cognitive_pools()

    user_doc = {
        "session_id": session_id,
        "name": name,
        "difficulty_level": "medium",
        "created_at": now,
        "quiz_state": {
            "asked_question_ids": [],
            "current_question_id": None,
            "current_question": None,
            "question_order": quiz_question_order,
            "selected_question_ids": quiz_question_order,
            "question_index": 0,
            "total_questions": 6,  # Round 1 only
            "complete": False,
        },
        "scenario_state": {
            "question_order": scenario_question_order,
            "selected_question_ids": scenario_question_order,
            "current_question_id": None,
            "current_question": None,
            "question_index": 0,
            "total_questions": 6,  # Round 2
            "complete": False,
        },
        "cognitive_state": {
            "pools": cognitive_pools,
            "pattern_complete": False,
            "memory_complete": False,
            "distraction_complete": False,
            "speed_complete": False,
            "all_complete": False,
        },
    }

    perf_doc = {
        "session_id": session_id,
        "quiz": {
            "attempts": [],
            "accuracy": 0.0,
            "reaction_time_avg_ms": 0.0,
            "answer_changes_total": 0,
            "logical_score": 0.0,
            "speed_score": 0.0,
            "consistency_score": 0.0,
            "complete": False,
        },
        "scenario": {
            "decisions": [],
            "accuracy": 0.0,
            "reaction_time_avg_ms": 0.0,
            "leadership_index": 0.0,
            "risk_pattern": "Balanced Thinker",
            "strategic_ability": 0.0,
            "emotional_intelligence": 0.0,
            "decision_confidence": 0.0,
            "complete": False,
        },
        "cognitive": {
            "focus_index": 0.0,
            "adaptability_score": 0.0,
            "cognitive_flexibility": 0.0,
            "mental_stability": 0.0,
            "pattern": None,
            "distraction": None,
            "memory": None,
            "speed_accuracy": None,
            "complete": False,
        },
        "analytics": {},
        "profile": {},
        "career_recommendations": [],
        "updated_at": now,
    }

    await sessions_collection.insert_one(user_doc)
    await performance_collection.insert_one(perf_doc)
    return session_id
