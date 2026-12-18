"""Checks that don't depend on the model following its instructions.

A prompt is a request, not a guarantee. These rules run on every draft and
decide which ones are safe enough to skip a person.
"""

from __future__ import annotations

import re

from .models import Draft, Review

MAX_LENGTH = 500

PROMISES = re.compile(
    r"\b(refund\w*|replac\w+|compensat\w*|discount\w*|promo ?code\w*|voucher\w*|free gift"
    r"|guarantee\w*|we(?:'ve| have| will|'ll) (?:sent|send|passed|pass|fixed|fix|contact\w*))\b"
    r"|возврат\w*|верн[её]м|замен\w+|скидк\w+|промокод\w*|компенс\w+|гарантир\w+"
    r"|(?:уже )?(?:передали|отправили|проверили|свяжемся)",
    re.IGNORECASE,
)
CONTACTS = re.compile(r"https?://|www\.|\S+@\S+\.\w+|\+?\d[\d\s()-]{7,}\d", re.IGNORECASE)
RISKY_REVIEW = re.compile(
    r"\b(allerg\w*|rash|burn\w*|injur\w*|hospital|lawyer|sue|court|fake|counterfeit)\b"
    r"|аллерги\w*|ожог\w*|травм\w*|суд\b|юрист\w*|подделк\w*",
    re.IGNORECASE,
)

ALPHABETS = {"latin": r"[a-zA-Z]", "cyrillic": r"[а-яА-ЯёЁ]", "armenian": r"[\u0531-\u0587]"}


def alphabet(text: str) -> str | None:
    """The alphabet most of the letters belong to. It can't tell English from French."""
    counts = {name: len(re.findall(pattern, text)) for name, pattern in ALPHABETS.items()}
    best = max(counts, key=counts.get)
    return best if counts[best] else None


def problems_in(review: Review, draft: Draft) -> list[str]:
    """Reasons the reply must not be published as it is."""
    found = []
    reply = draft.reply.strip()
    if not reply:
        found.append("the reply is empty")
    if len(reply) > MAX_LENGTH:
        found.append(f"the reply is longer than {MAX_LENGTH} characters")
    if match := PROMISES.search(reply):
        found.append(f'possible promise: "{match.group()}"')
    if CONTACTS.search(reply):
        found.append("the reply has a link or contact details")
    if reply and alphabet(review.text) and alphabet(reply) != alphabet(review.text):
        found.append("the reply uses another alphabet than the review")
    return found


def reasons_for_person(review: Review, draft: Draft) -> list[str]:
    """Why a person must look first. An empty list means automatic approval is allowed."""
    reasons = problems_in(review, draft)
    if review.rating <= 3:
        reasons.append(f"rating is {review.rating}")
    if draft.needs_person:
        reasons.append("the model asked for a person")
    if draft.topic != "praise":
        reasons.append(f"topic is {draft.topic}")
    if match := RISKY_REVIEW.search(review.text):
        reasons.append(f'sensitive word in the review: "{match.group()}"')
    return reasons
