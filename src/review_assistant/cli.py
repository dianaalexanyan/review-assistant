"""Commands: draft, review, export, evaluate."""

from __future__ import annotations

import argparse
import getpass
import json
from importlib.resources import files

from .drafters import ClaudeDrafter, TemplateDrafter
from .evaluate import evaluate
from .models import Review
from .process import process
from .store import Store


def load_labelled() -> list[dict]:
    return json.loads((files(__package__) / "reviews.json").read_text(encoding="utf-8"))


def decide(store: Store, person: str) -> None:
    waiting = store.with_status("waiting")
    for number, item in enumerate(waiting, start=1):
        review = item["review"]
        print(f"\n[{number}/{len(waiting)}] {review.product}, {review.rating}/5")
        print(f"Review: {review.text}")
        print(f"Draft:  {item['reply'] or '(none)'}")
        print(f"Check:  {'; '.join(item['reasons'])}")
        while True:
            answer = input("[a]pprove, [e]dit, [s]kip, [q]uit: ").strip().lower()
            if answer == "q":
                return
            if answer == "s":
                store.skip(review.id, person)
                break
            if answer in ("a", "e"):
                reply = item["reply"] if answer == "a" else input("New reply: ")
                try:
                    store.approve(review.id, reply, person)
                    break
                except ValueError as error:
                    print(error)


def main() -> None:
    parser = argparse.ArgumentParser(description="Draft and approve replies to reviews")
    parser.add_argument("command", choices=["draft", "review", "export", "evaluate"])
    parser.add_argument("--no-ai", action="store_true", help="use templates, no API key needed")
    parser.add_argument("--db", default="replies.db")
    args = parser.parse_args()

    if args.command == "evaluate":
        result = evaluate(load_labelled(), TemplateDrafter() if args.no_ai else ClaudeDrafter())
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    store = Store(args.db)
    if args.command == "draft":
        reviews = [Review.model_validate(item["review"]) for item in load_labelled()]
        count = process(reviews, TemplateDrafter() if args.no_ai else ClaudeDrafter(), store)
        print(f"New reviews: {count}")
        print(f"Approved by the rules: {len(store.with_status('approved'))}")
        print(f"Waiting for a person: {len(store.with_status('waiting'))}")
    elif args.command == "review":
        decide(store, getpass.getuser())
    else:
        approved = store.with_status("approved")
        print(json.dumps({i["review_id"]: i["reply"] for i in approved}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
