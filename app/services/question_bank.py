from __future__ import annotations

import json
import random
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "logical_questions.json"


def _load_question_bank() -> list[dict]:
    if not DATA_PATH.exists():
        return []
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


QUESTION_BANK = _load_question_bank()
QUESTION_BY_ID = {question["id"]: question for question in QUESTION_BANK}
SETS_AVAILABLE = set(q.get("set") for q in QUESTION_BANK if q.get("set"))


def get_question_by_id(question_id: str) -> dict | None:
    return QUESTION_BY_ID.get(question_id)


def select_quiz_questions() -> list[dict]:
    if not QUESTION_BANK:
        return []

    set_num = random.choice(list(SETS_AVAILABLE))
    selected = [q for q in QUESTION_BANK if q.get("set") == set_num]
    random.shuffle(selected)
    return selected
