# Does retrieval find the right text?

The assistant can only use a document well if retrieval picks the right part of it. This test checks that step.

It uses one sample document (`app/data/sample_plan.txt`) and 20 questions worded differently from the text. A question passes when the exact answer is inside one of the three chunks that go to the LLM.

| Chunking | Chunks | Answer in top 3 | Answer ranked first |
|---|---|---|---|
| Cut every 500 characters | 11 | 14 / 20 | 10 / 20 |
| Follow paragraphs and sentences | 22 | **20 / 20** | **19 / 20** |

Measured on the live server on 27 December 2026, with `gemini-embedding-001` at 768 dimensions.

## What went wrong at first

"How much protein do I need in a day?" was a miss, although the document answers it directly. The old code cut the text every 500 characters, so that sentence shared a chunk with an unrelated topic and the embedding was a mix of both. Now a chunk stays inside one paragraph and never cuts a sentence.

## Limits

- One short, tidy document and 20 questions is a small test. A 20 / 20 here does not mean that retrieval never fails.
- PDFs often lose their paragraph breaks, so their chunks will be less clean than these.
- It checks retrieval only, not the wording of the final answer.

## Run it

```bash
python evals/retrieval_eval.py https://growthx-backend-2ihu.onrender.com
```
