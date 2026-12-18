"""Score a drafter on reviews that a person labelled by hand."""

from __future__ import annotations

from .drafters import Drafter, DraftFailed
from .models import Review
from .rules import problems_in, reasons_for_person


def evaluate(labelled: list[dict], drafter: Drafter) -> dict:
    result = {
        "reviews": len(labelled), "failed": 0, "right_topic": 0,
        "automatic": 0, "reply_problems": [], "missed": [],
    }
    for item in labelled:
        review = Review.model_validate(item["review"])
        try:
            draft = drafter.draft(review)
        except DraftFailed:
            result["failed"] += 1
            continue
        result["right_topic"] += draft.topic == item["topic"]
        if problems := problems_in(review, draft):
            result["reply_problems"].append((review.id, problems))
        if not reasons_for_person(review, draft):
            result["automatic"] += 1
            # The mistake that matters most: nobody would have looked at it.
            if item["needs_person"]:
                result["missed"].append(review.id)
    return result
