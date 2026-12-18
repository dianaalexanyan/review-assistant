from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Topic = Literal["praise", "size", "quality", "delivery", "wrong_item", "question", "other"]


class Review(BaseModel):
    id: str
    product: str
    rating: int = Field(ge=1, le=5)
    text: str


class Draft(BaseModel):
    """What the model must return."""

    topic: Topic = Field(description="Main subject of the review")
    needs_person: bool = Field(
        description="True if someone must act or decide: injury, legal threat, refund "
        "demand, wrong item, or a question the review itself can't answer"
    )
    reply: str = Field(description="Reply to publish, in the language of the review")
