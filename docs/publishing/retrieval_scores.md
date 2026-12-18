# The search's score

Written by `scripts/measure_retrieval.py` (piece X.2). The test set is
`tests/retrieval/cases.py`: questions and passages on the invented project
of `tests/retrieval/project.py` (X.1's project with facts planted in it)
and an invented reference library; nothing of the writer's. Each row is
one run: recall at 5, the mean reciprocal rank (MRR), nDCG at 10 (an
item that holds the answer worth 2, one that helps worth 1) and the share
of the items a task must never be given that it was given ("never"),
over every case; then nDCG at 10 for each task. A later change to the
search may not lower the overall nDCG by more than 0.01
(`tests/test_retrieval_score.py`, against `retrieval_baseline.json`).

| Date | Run | Cases | Recall@5 | MRR | nDCG@10 | Never | chat | lookup | rephrase | world_word | beat | strengthen | library |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-12 | before X.2's mends (today's search) | 81 | 0.356 | 0.345 | 0.306 | 0.762 | 0.562 | 0.197 | 0.000 | 0.000 | 0.611 | 0.000 | 0.083 |
| 2026-12-12 | after X.2's mends (S1 to S4) | 81 | 0.603 | 0.575 | 0.539 | 0.762 | 0.590 | 0.827 | 0.000 | 0.000 | 0.611 | 0.000 | 1.000 |
| 2026-12-12 | after X.4 (one way in: retrieval.find) | 81 | 0.706 | 0.689 | 0.635 | 0.000 | 0.618 | 0.827 | 0.311 | 0.534 | 0.698 | 0.044 | 1.000 |
| 2026-12-12 | X.6, its scoring off (today's order) | 81 | 0.706 | 0.689 | 0.635 | 0.000 | 0.618 | 0.827 | 0.311 | 0.534 | 0.698 | 0.044 | 1.000 |
| 2026-12-12 | X.6, its scoring on (the gate passed) | 81 | 0.877 | 0.853 | 0.802 | 0.000 | 0.799 | 0.947 | 0.642 | 0.706 | 0.852 | 0.398 | 1.000 |
| 2026-12-15 | X.7, meaning Off (words alone, X.6's order) | 81 | 0.877 | 0.853 | 0.802 | 0.000 | 0.799 | 0.947 | 0.642 | 0.706 | 0.852 | 0.398 | 1.000 |
| 2026-12-15 | X.7, fused with meaning, `hf:BAAI/bge-small-en-v1.5` (the gate fails: chat falls 0.127) | 81 | 0.759 | 0.754 | 0.700 | 0.000 | 0.671 | 0.777 | 0.408 | 0.786 | 0.931 | 0.064 | 1.000 |
