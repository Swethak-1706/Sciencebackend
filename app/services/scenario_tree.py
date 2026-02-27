SCENARIO_TREE = {
    "step-1": {
        "prompt": "Your team is behind schedule with a critical release. What do you do first?",
        "choices": [
            {"choice_id": "a", "label": "Call a focused triage meeting"},
            {"choice_id": "b", "label": "Push the deadline immediately"},
            {"choice_id": "c", "label": "Work silently overnight"},
        ],
        "next": {"a": "step-2a", "b": "step-2b", "c": "step-2c"},
    },
    "step-2a": {
        "prompt": "Two options emerge: reduce features or split work across pods. Choose.",
        "choices": [
            {"choice_id": "a1", "label": "Reduce non-critical features"},
            {"choice_id": "a2", "label": "Split work across pods"},
        ],
        "next": {"a1": "step-3", "a2": "step-3"},
    },
    "step-2b": {
        "prompt": "Leadership asks for mitigation plan after the delay notice.",
        "choices": [
            {"choice_id": "b1", "label": "Present phased recovery milestones"},
            {"choice_id": "b2", "label": "Wait for team feedback first"},
        ],
        "next": {"b1": "step-3", "b2": "step-3"},
    },
    "step-2c": {
        "prompt": "Your team notices burnout risk. How do you respond?",
        "choices": [
            {"choice_id": "c1", "label": "Redistribute workload transparently"},
            {"choice_id": "c2", "label": "Keep current approach to hit timeline"},
        ],
        "next": {"c1": "step-3", "c2": "step-3"},
    },
    "step-3": {
        "prompt": "Post-release reflection: what is your focus for the next sprint?",
        "choices": [
            {"choice_id": "f1", "label": "Process optimization and retrospectives"},
            {"choice_id": "f2", "label": "Aggressive new feature velocity"},
            {"choice_id": "f3", "label": "Team resilience and mentorship"},
        ],
        "next": {},
    },
}
