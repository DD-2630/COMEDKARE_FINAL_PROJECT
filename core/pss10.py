"""Validated Perceived Stress Scale (PSS-10) Implementation (Cohen et al., 1983).

Handles scoring, reverse-scoring of positive items (4, 5, 7, 8),
categorization, and confidential self-care guidance generation.
"""

from typing import Dict, List

PSS10_QUESTIONS: List[Dict[str, object]] = [
    {
        "id": 1,
        "text": "In the last month, how often have you been upset because of something that happened unexpectedly?",
        "is_reversed": False,
    },
    {
        "id": 2,
        "text": "In the last month, how often have you felt that you were unable to control the important things in your life?",
        "is_reversed": False,
    },
    {
        "id": 3,
        "text": "In the last month, how often have you felt nervous and 'stressed'?",
        "is_reversed": False,
    },
    {
        "id": 4,
        "text": "In the last month, how often have you felt confident about your ability to handle your personal problems?",
        "is_reversed": True,
    },
    {
        "id": 5,
        "text": "In the last month, how often have you felt that things were going your way?",
        "is_reversed": True,
    },
    {
        "id": 6,
        "text": "In the last month, how often have you found that you could not cope with all the things that you had to do?",
        "is_reversed": False,
    },
    {
        "id": 7,
        "text": "In the last month, how often have you been able to control irritations in your life?",
        "is_reversed": True,
    },
    {
        "id": 8,
        "text": "In the last month, how often have you felt that you were on top of things?",
        "is_reversed": True,
    },
    {
        "id": 9,
        "text": "In the last month, how often have you been angered because of things that were outside of your control?",
        "is_reversed": False,
    },
    {
        "id": 10,
        "text": "In the last month, how often have you felt difficulties were piling up so high that you could not overcome them?",
        "is_reversed": False,
    },
]

# 0-indexed indices of items that require reverse scoring (1-indexed 4, 5, 7, 8)
REVERSED_INDICES = {3, 4, 6, 7}

SCALE_OPTIONS = [
    (0, "0 - Never"),
    (1, "1 - Almost Never"),
    (2, "2 - Sometimes"),
    (3, "3 - Fairly Often"),
    (4, "4 - Very Often"),
]


def score_pss10(responses: List[int]) -> Dict[str, object]:
    """Calculate the Cohen PSS-10 score from 10 Likert responses (0 to 4).

    Reverse-scores items 4, 5, 7, and 8 (0-indexed indices 3, 4, 6, 7): reversed_val = 4 - val.
    Returns:
        dict: {
            "total_score": int (0-40),
            "category": str ("Low Stress" | "Moderate Stress" | "High Stress"),
            "self_care_message": str
        }
    """
    if len(responses) != 10:
        raise ValueError(f"PSS-10 requires exactly 10 responses, got {len(responses)}")

    scored_values: List[int] = []
    for idx, val in enumerate(responses):
        if not isinstance(val, int) or val < 0 or val > 4:
            raise ValueError(f"Response at index {idx} must be an integer between 0 and 4, got {val}")
        if idx in REVERSED_INDICES:
            scored_values.append(4 - val)
        else:
            scored_values.append(val)

    total_score = sum(scored_values)

    if total_score <= 13:
        category = "Low Stress"
        self_care_message = (
            "Your stress level is currently in the Low range. Keep up your healthy routines, "
            "regular physical training, adequate rest, and strong communication with family and peers."
        )
    elif total_score <= 26:
        category = "Moderate Stress"
        self_care_message = (
            "Your stress level is in the Moderate range. Operational demands may be building up. "
            "Prioritize sleep hygiene, utilize scheduled rest periods, and consider speaking informally "
            "with your unit peer supporter or welfare representative."
        )
    else:
        category = "High Stress"
        self_care_message = (
            "Your stress level is currently in the High range. Cumulative operational strain and fatigue "
            "are significant. We strongly encourage requesting a confidential, non-punitive consultation "
            "with the unit Welfare Counselor for supportive decompression."
        )

    return {
        "total_score": total_score,
        "category": category,
        "self_care_message": self_care_message,
    }
