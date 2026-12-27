"""Measure how often retrieval finds the chunk that holds the answer.

Runs against a live server, so it tests the real embeddings and the real database:

    python evals/retrieval_eval.py https://growthx-backend-2ihu.onrender.com

It opens a demo account, which already has app/data/sample_plan.txt uploaded, and asks
20 questions worded differently from the document. A question counts as a hit when the
exact answer text is inside one of the returned chunks.
"""

import json
import sys
from pathlib import Path

import httpx

QUESTIONS = json.loads((Path(__file__).parent / "questions.json").read_text(encoding="utf-8"))


def main(base_url: str) -> None:
    with httpx.Client(base_url=base_url, timeout=120) as client:
        token = client.post("/auth/demo").raise_for_status().json()["access_token"]
        client.headers["Authorization"] = f"Bearer {token}"

        ranks = []
        for item in QUESTIONS:
            results = client.get("/documents/search", params={"q": item["question"]}).raise_for_status().json()
            texts = [" ".join(result["content"].split()) for result in results]
            rank = next((i for i, text in enumerate(texts, 1) if item["answer"] in text), None)
            ranks.append(rank)
            print(f"{'rank ' + str(rank) if rank else 'MISS  '}  {item['question']}")

    total = len(ranks)
    print(f"\nTop 1: {sum(r == 1 for r in ranks)}/{total}")
    print(f"Top 3: {sum(r is not None for r in ranks)}/{total}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000")
