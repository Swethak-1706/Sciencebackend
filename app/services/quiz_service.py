from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException

from app.database import performance_collection, users_collection
from app.utils.scoring import clamp, safe_percent
from app.services.question_bank import get_question_by_id, select_quiz_questions

DIFFICULTY_ORDER = ["easy", "medium", "hard"]


def _next_difficulty(current: str, accuracy: float) -> str:
    index = DIFFICULTY_ORDER.index(current)
    if accuracy > 75.0:
        return DIFFICULTY_ORDER[min(index + 1, len(DIFFICULTY_ORDER) - 1)]
    if accuracy < 40.0:
        return DIFFICULTY_ORDER[max(index - 1, 0)]
    return current


async def get_next_question(session_id: str, round: int, test_type: str) -> dict:
    user = await users_collection.find_one({"session_id": session_id})
    if not user:
        raise HTTPException(status_code=404, detail="Session not found")

    # Validate that quiz test type is only for round 1
    if test_type == "quiz" and round != 1:
        raise HTTPException(
            status_code=400, 
            detail="Quiz is only for Round 1. Use scenario for Round 2 and cognitive for Round 3."
        )
    
    if test_type != "quiz":
        raise HTTPException(
            status_code=400, 
            detail="This endpoint only handles quiz questions. Use /scenario or /cognitive for other rounds."
        )

    quiz_state = user["quiz_state"]
    if quiz_state["complete"]:
        raise HTTPException(status_code=400, detail="Round 1 (Quiz) already complete")

    current_question = quiz_state.get("current_question")
    if current_question:
        return {
            "session_id": session_id,
            "question_id": current_question["id"],
            "text": current_question["text"],
            "options": current_question["options"],
            "difficulty": current_question["difficulty"],
            "index": quiz_state["question_index"] + 1,
            "total": quiz_state["total_questions"],
            "round": 1,
            "test_type": "quiz",
        }

    question_order = quiz_state.get("question_order")
    if not question_order or len(question_order) < 6:
        raise HTTPException(status_code=500, detail="Question order not properly initialized")

    if quiz_state["question_index"] >= len(question_order):
        await users_collection.update_one(
            {"session_id": session_id},
            {"$set": {"quiz_state.complete": True}},
        )
        raise HTTPException(status_code=400, detail="Round 1 (Quiz) already complete")

    question_id = question_order[quiz_state["question_index"]]
    question = get_question_by_id(question_id)
    if not question:
        raise HTTPException(status_code=500, detail="Question not found in bank")

    await users_collection.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "quiz_state.current_question_id": question["id"],
                "quiz_state.current_question": question,
            }
        },
    )

    return {
        "session_id": session_id,
        "question_id": question["id"],
        "text": question["text"],
        "options": question["options"],
        "difficulty": question["difficulty"],
        "index": quiz_state["question_index"] + 1,
        "total": quiz_state["total_questions"],
        "round": 1,
        "test_type": "quiz",
    }


async def submit_answer(payload: dict) -> dict:
    session_id = payload["session_id"]
    round_num = payload.get("round", 1)
    test_type = payload.get("test_type", "quiz")
    
    # Quiz is only for Round 1
    if round_num != 1 or test_type != "quiz":
        raise HTTPException(
            status_code=400, 
            detail="Quiz endpoint is only for Round 1"
        )
    
    user = await users_collection.find_one({"session_id": session_id})
    perf = await performance_collection.find_one({"session_id": session_id})

    if not user or not perf:
        raise HTTPException(status_code=404, detail="Session not found")

    question_id = payload["question_id"]
    question = user["quiz_state"].get("current_question")
    if not question or question["id"] != question_id:
        raise HTTPException(status_code=404, detail="Question not found")

    if user["quiz_state"].get("current_question_id") != question_id:
        raise HTTPException(status_code=400, detail="Unexpected question submission")

    question_order = user["quiz_state"].get("question_order", [])
    expected_id = question_order[user["quiz_state"]["question_index"]] if question_order else None
    if expected_id and expected_id != question_id:
        raise HTTPException(status_code=400, detail="Question order mismatch")

    correct = payload["selected_option"] == question["correct_option"]
    
    # Track attempts
    attempts = perf["quiz"]["attempts"]
    attempts.append(
        {
            "question_id": question_id,
            "difficulty": question["difficulty"],
            "selected_option": payload["selected_option"],
            "correct": correct,
            "time_taken_ms": payload["time_taken_ms"],
            "answer_changes": payload["answer_changes"],
        }
    )

    # Calculate stats
    next_index = user["quiz_state"]["question_index"] + 1
    total_attempts = len(attempts)
    total_correct = sum(1 for entry in attempts if entry["correct"])
    accuracy = safe_percent(total_correct, total_attempts)
    reaction_avg = sum(entry["time_taken_ms"] for entry in attempts) / total_attempts
    answer_changes_total = sum(entry["answer_changes"] for entry in attempts)
    consistency = clamp(100 - ((answer_changes_total / total_attempts) * 20))

    logical_score = clamp(accuracy)
    speed_score = clamp(100 - (reaction_avg / 120))
    consistency_score = consistency

    next_difficulty = _next_difficulty(user["difficulty_level"], accuracy)
    
    # Round 1 complete when all 6 questions answered
    round_complete = next_index >= 6
    quiz_complete = round_complete
    
    # Calculate best time
    best_time = min(a["time_taken_ms"] for a in attempts) if attempts else 0
    
    await performance_collection.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "quiz.attempts": attempts,
                "quiz.accuracy": round(accuracy, 2),
                "quiz.reaction_time_avg_ms": round(reaction_avg, 2),
                "quiz.answer_changes_total": answer_changes_total,
                "quiz.consistency": round(consistency, 2),
                "quiz.logical_score": round(logical_score, 2),
                "quiz.speed_score": round(speed_score, 2),
                "quiz.consistency_score": round(consistency_score, 2),
                "quiz.complete": quiz_complete,
                "quiz.best_time_ms": best_time,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )

    await users_collection.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "difficulty_level": next_difficulty,
                "quiz_state.current_question_id": None,
                "quiz_state.current_question": None,
                "quiz_state.question_index": next_index,
                "quiz_state.complete": quiz_complete,
            },
            "$push": {"quiz_state.asked_question_ids": question_id},
        },
    )

    # Determine next round (2 for scenario, 3 for cognitive, None if all complete)
    next_round = 2 if round_complete else None
    all_rounds_complete = False  # Will be true only after round 3 (cognitive) complete

    return {
        "correct": correct,
        "next_difficulty": next_difficulty,
        "quiz_complete": quiz_complete,
        "round_complete": round_complete,
        "all_rounds_complete": all_rounds_complete,
        "current_round": 1,
        "next_round": next_round,
        "questions_answered": next_index,
        "total_questions": 6,
        "question_index": next_index,
        "logical_score": round(logical_score, 2),
        "speed_score": round(speed_score, 2),
        "consistency_score": round(consistency_score, 2),
        "best_time_ms": best_time,
        "performance": {
            "accuracy": round(accuracy, 2),
            "reaction_time_ms": round(reaction_avg, 2),
            "consistency": round(consistency, 2),
            "logical_score": round(logical_score, 2),
            "speed_score": round(speed_score, 2),
            "consistency_score": round(consistency_score, 2),
        },
    }
