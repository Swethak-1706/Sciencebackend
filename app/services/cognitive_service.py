from __future__ import annotations

import json
import random
from collections import Counter
from datetime import datetime, timezone
from math import sqrt
from pathlib import Path

from fastapi import HTTPException

from app.database import performance_collection
from app.utils.scoring import clamp, safe_percent


def _load_cognitive_tests() -> dict:
    """Load cognitive test pools from JSON"""
    tests_file = Path(__file__).parent.parent / "data" / "cognitive_tests.json"
    with open(tests_file, "r") as f:
        return json.load(f)


COGNITIVE_TESTS = _load_cognitive_tests()


def select_cognitive_pools() -> dict:
    """
    Select one random pool from each cognitive test type.
    Returns a dict with pattern, memory, distraction, speed pools.
    """
    pools = {}
    
    # Select one pool from each test type
    for test_type in ["pattern_switching", "memory_recall", "distraction", "speed_accuracy"]:
        test_data = COGNITIVE_TESTS[test_type]
        pool_choices = ["poolA", "poolB", "poolC"]
        selected_pool_key = random.choice(pool_choices)
        pools[test_type] = test_data[selected_pool_key]
    
    return pools


def get_cognitive_test(test_type: str, pool_key: str) -> dict:
    """Get a specific cognitive test pool"""
    return COGNITIVE_TESTS[test_type][pool_key]



async def _load(session_id: str) -> dict:
    perf = await performance_collection.find_one({"session_id": session_id})
    if not perf:
        raise HTTPException(status_code=404, detail="Session not found")
    return perf


def _mean(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def _std_dev(values: list[float]) -> float:
    if len(values) <= 1:
        return 0.0
    avg = _mean(values)
    variance = sum((value - avg) ** 2 for value in values) / len(values)
    return sqrt(variance)


def _timing_score(avg_ms: float, baseline_ms: float) -> float:
    if baseline_ms <= 0:
        return 0.0
    penalty = max(avg_ms - baseline_ms, 0.0)
    return clamp(100.0 - (penalty / baseline_ms) * 100.0)


def _aggregate_scores(cognitive: dict) -> dict:
    pattern_scores = (cognitive.get("pattern") or {}).get("scores", {})
    memory_scores = (cognitive.get("memory") or {}).get("scores", {})
    distraction_scores = (cognitive.get("distraction") or {}).get("scores", {})
    speed_scores = (cognitive.get("speed_accuracy") or {}).get("scores", {})

    focus_index = clamp(
        (memory_scores.get("working_memory_score", 0.0) * 0.55)
        + (distraction_scores.get("focus_index", 0.0) * 0.45)
    )
    adaptability_score = clamp(
        (pattern_scores.get("adaptability_score", 0.0) * 0.75)
        + (speed_scores.get("pressure_adjusted_accuracy", 0.0) * 0.25)
    )
    cognitive_flexibility = clamp(pattern_scores.get("cognitive_flexibility_score", 0.0))
    mental_stability = clamp(
        (speed_scores.get("mental_stability", 0.0) * 0.6)
        + (distraction_scores.get("distraction_resistance", 0.0) * 0.4)
    )

    return {
        "focus_index": round(focus_index, 2),
        "adaptability_score": round(adaptability_score, 2),
        "cognitive_flexibility": round(cognitive_flexibility, 2),
        "mental_stability": round(mental_stability, 2),
    }


async def submit_pattern(payload: dict) -> dict:
    sequence_length = int(payload["sequence_length"])
    rule_switch_at = int(payload["rule_switch_at"])
    switch_at_ms = int(payload["switch_at_ms"])
    responses = payload["responses"]

    if rule_switch_at >= sequence_length:
        raise HTTPException(status_code=400, detail="rule_switch_at must be less than sequence_length")
    if len(responses) != sequence_length:
        raise HTTPException(status_code=400, detail="responses length must match sequence_length")

    pre_switch = [response for response in responses if int(response["item_index"]) <= rule_switch_at]
    post_switch = [response for response in responses if int(response["item_index"]) > rule_switch_at]

    if not post_switch:
        raise HTTPException(status_code=400, detail="Pattern test must include responses after rule switch")

    incorrect_responses = sum(
        1 for response in responses if response["selected_rule"].strip() != response["expected_rule"].strip()
    )
    pre_switch_accuracy = safe_percent(
        sum(1 for response in pre_switch if response["selected_rule"].strip() == response["expected_rule"].strip()),
        len(pre_switch),
    )
    post_switch_accuracy = safe_percent(
        sum(1 for response in post_switch if response["selected_rule"].strip() == response["expected_rule"].strip()),
        len(post_switch),
    )

    first_post_switch_correct = next(
        (
            response
            for response in sorted(post_switch, key=lambda item: int(item["item_index"]))
            if response["selected_rule"].strip() == response["expected_rule"].strip()
        ),
        None,
    )

    if first_post_switch_correct:
        adaptation_time_ms = max(int(first_post_switch_correct["answered_at_ms"]) - switch_at_ms, 0)
    else:
        adaptation_time_ms = int(_mean([float(response["reaction_time_ms"]) for response in post_switch])) + 2000

    avg_reaction_time_ms = _mean([float(response["reaction_time_ms"]) for response in responses])
    reaction_time_score = _timing_score(avg_reaction_time_ms, baseline_ms=1800.0)
    adaptation_speed_score = _timing_score(float(adaptation_time_ms), baseline_ms=5000.0)
    error_control_score = 100.0 - safe_percent(incorrect_responses, sequence_length)

    adaptability_score = clamp(
        (post_switch_accuracy * 0.40)
        + (adaptation_speed_score * 0.40)
        + (error_control_score * 0.20)
    )
    cognitive_flexibility_score = clamp(
        (post_switch_accuracy * 0.45)
        + (pre_switch_accuracy * 0.15)
        + (reaction_time_score * 0.20)
        + (adaptation_speed_score * 0.20)
    )

    raw_metrics = {
        "sequence_length": sequence_length,
        "rule_switch_at": rule_switch_at,
        "switch_at_ms": switch_at_ms,
        "avg_reaction_time_ms": round(avg_reaction_time_ms, 2),
        "incorrect_responses": incorrect_responses,
        "pre_switch_accuracy": round(pre_switch_accuracy, 2),
        "post_switch_accuracy": round(post_switch_accuracy, 2),
        "adaptation_time_ms": adaptation_time_ms,
    }

    scores = {
        "adaptability_score": round(adaptability_score, 2),
        "cognitive_flexibility_score": round(cognitive_flexibility_score, 2),
    }

    summary = (
        f"Rule switched at item {rule_switch_at}; adaptation time was {adaptation_time_ms} ms with "
        f"{incorrect_responses} errors."
    )

    return await _store_and_build_response(
        session_id=payload["session_id"],
        test_type="pattern",
        test_payload=payload,
        raw_metrics=raw_metrics,
        test_scores=scores,
        summary=summary,
    )


async def submit_distraction(payload: dict) -> dict:
    correct_clicks = int(payload["correct_clicks"])
    incorrect_clicks = int(payload["incorrect_clicks"])
    delays = [float(value) for value in payload["reaction_delays_ms"]]

    total_clicks = correct_clicks + incorrect_clicks

    if total_clicks <= 0:
        click_accuracy = 0.0
        error_rate = 100.0
    else:
        click_accuracy = safe_percent(correct_clicks, total_clicks)
        error_rate = safe_percent(incorrect_clicks, total_clicks)
    avg_delay = _mean(delays)
    delay_std = _std_dev(delays)
    reaction_speed_score = _timing_score(avg_delay, baseline_ms=1200.0)
    consistency_score = _timing_score(delay_std, baseline_ms=600.0)

    focus_index = clamp(
        (click_accuracy * 0.50)
        + (reaction_speed_score * 0.30)
        + (consistency_score * 0.20)
    )
    distraction_resistance = clamp(
        ((100.0 - error_rate) * 0.45)
        + (consistency_score * 0.35)
        + (reaction_speed_score * 0.20)
    )

    raw_metrics = {
        "correct_clicks": correct_clicks,
        "incorrect_clicks": incorrect_clicks,
        "total_clicks": total_clicks,
        "avg_reaction_delay_ms": round(avg_delay, 2),
        "reaction_delay_std_ms": round(delay_std, 2),
        "error_rate": round(error_rate, 2),
        "accuracy": round(click_accuracy, 2),
    }

    scores = {
        "focus_index": round(focus_index, 2),
        "distraction_resistance": round(distraction_resistance, 2),
    }

    summary = (
        f"Distraction handling produced {round(click_accuracy, 2)}% click accuracy with "
        f"{incorrect_clicks} distraction errors."
    )

    return await _store_and_build_response(
        session_id=payload["session_id"],
        test_type="distraction",
        test_payload=payload,
        raw_metrics=raw_metrics,
        test_scores=scores,
        summary=summary,
    )


async def submit_memory(payload: dict) -> dict:
    original_sequence = [str(item).strip() for item in payload["original_sequence"]]
    recalled_sequence = [str(item).strip() for item in payload["recalled_sequence"]]
    recall_time_ms = int(payload["recall_time_ms"])

    if not all(original_sequence):
        raise HTTPException(status_code=400, detail="original_sequence cannot contain empty values")

    original_counter = Counter(original_sequence)
    recalled_counter = Counter(recalled_sequence)
    correct_recall_count = sum(
        min(original_counter[token], recalled_counter.get(token, 0)) for token in original_counter
    )

    comparable_length = min(len(original_sequence), len(recalled_sequence))
    ordered_matches = sum(
        1
        for index in range(comparable_length)
        if original_sequence[index] == recalled_sequence[index]
    )

    recall_accuracy = safe_percent(correct_recall_count, len(original_sequence))
    order_accuracy = safe_percent(ordered_matches, len(original_sequence))
    omissions = max(len(original_sequence) - correct_recall_count, 0)
    intrusions = max(len(recalled_sequence) - correct_recall_count, 0)
    recall_speed_score = _timing_score(float(recall_time_ms), baseline_ms=12000.0)

    working_memory_score = clamp(
        (recall_accuracy * 0.50)
        + (order_accuracy * 0.35)
        + (recall_speed_score * 0.15)
    )

    raw_metrics = {
        "original_items": len(original_sequence),
        "recalled_items": len(recalled_sequence),
        "correct_recall_count": correct_recall_count,
        "order_accuracy": round(order_accuracy, 2),
        "recall_accuracy": round(recall_accuracy, 2),
        "omissions": omissions,
        "intrusions": intrusions,
        "recall_time_ms": recall_time_ms,
    }

    scores = {
        "working_memory_score": round(working_memory_score, 2),
    }

    summary = (
        f"Recalled {correct_recall_count}/{len(original_sequence)} items with "
        f"{round(order_accuracy, 2)}% order accuracy."
    )

    return await _store_and_build_response(
        session_id=payload["session_id"],
        test_type="memory",
        test_payload=payload,
        raw_metrics=raw_metrics,
        test_scores=scores,
        summary=summary,
    )


async def submit_speed_accuracy(payload: dict) -> dict:
    total_questions = int(payload["total_questions"])
    correct_answers = int(payload["correct_answers"])
    average_response_time = int(payload["average_response_time"])

    if correct_answers > total_questions:
        raise HTTPException(status_code=400, detail="correct_answers cannot exceed total_questions")

    error_count = total_questions - correct_answers
    accuracy = safe_percent(correct_answers, total_questions)
    time_pressure_score = _timing_score(float(average_response_time), baseline_ms=1800.0)

    pressure_adjusted_accuracy = clamp((accuracy * 0.75) + (time_pressure_score * 0.25))
    stability_penalty = abs(accuracy - time_pressure_score)
    mental_stability = clamp((pressure_adjusted_accuracy * 0.70) + ((100.0 - stability_penalty) * 0.30))

    raw_metrics = {
        "total_questions": total_questions,
        "correct_answers": correct_answers,
        "error_count": error_count,
        "accuracy": round(accuracy, 2),
        "average_response_time": average_response_time,
        "time_pressure_score": round(time_pressure_score, 2),
    }

    scores = {
        "pressure_adjusted_accuracy": round(pressure_adjusted_accuracy, 2),
        "mental_stability": round(mental_stability, 2),
    }

    summary = (
        f"Solved {correct_answers}/{total_questions} under time pressure with "
        f"{average_response_time} ms average response time."
    )

    return await _store_and_build_response(
        session_id=payload["session_id"],
        test_type="speed_accuracy",
        test_payload=payload,
        raw_metrics=raw_metrics,
        test_scores=scores,
        summary=summary,
    )


async def _store_and_build_response(
    session_id: str,
    test_type: str,
    test_payload: dict,
    raw_metrics: dict,
    test_scores: dict,
    summary: str,
) -> dict:
    perf = await _load(session_id)
    cognitive = perf.get("cognitive") or {}
    cognitive[test_type] = {
        "input": test_payload,
        "raw_metrics": raw_metrics,
        "scores": test_scores,
        "summary": summary,
        "submitted_at": datetime.now(timezone.utc),
    }

    aggregate_scores = _aggregate_scores(cognitive)
    await _persist(session_id, cognitive, aggregate_scores)

    return {
        "session_id": session_id,
        "test_type": test_type,
        "raw_metrics": raw_metrics,
        "cognitive_scores": {
            **test_scores,
            **aggregate_scores,
        },
        "summary": summary,
    }


async def _persist(session_id: str, cognitive: dict, aggregate_scores: dict) -> None:
    await performance_collection.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "cognitive": {
                    **cognitive,
                    **aggregate_scores,
                },
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
