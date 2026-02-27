from __future__ import annotations


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def safe_percent(numerator: float, denominator: float) -> float:
    if denominator <= 0:
        return 0.0
    return (numerator / denominator) * 100.0


def performance_band(score: float) -> str:
    if score >= 80:
        return "high"
    if score >= 55:
        return "moderate"
    return "needs_improvement"
