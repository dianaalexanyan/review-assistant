from __future__ import annotations

from collections.abc import Iterable

from .drafters import Drafter, DraftFailed
from .models import Review
from .rules import reasons_for_person
from .store import Store


def process(reviews: Iterable[Review], drafter: Drafter, store: Store) -> int:
    """Draft a reply for each new review. Returns how many were processed."""
    count = 0
    for review in reviews:
        if store.has(review.id):
            continue
        try:
            draft = drafter.draft(review)
            reasons = reasons_for_person(review, draft)
        except DraftFailed as error:
            draft, reasons = None, [f"no draft: {error}"]
        store.add(review, draft, reasons)
        count += 1
    return count
