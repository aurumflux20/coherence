# Eval v3 — plan (not yet built)

**Why:** every fix since 0.11.0 was made by reading v1-dev or v2 errors (v2 only through its
published summary), so neither set can measure them. v2 was scored once, on code before
0.11.1. The fixes on branch `claude/coherence-known-misses` are proven only by unit tests and
`evals/probe_known_holes.py` (14 of 14).

**Target the owner set:** a verdict accuracy that can honestly be called 99%.

## How big v3 has to be
Wilson 95% lower bound for verdict accuracy, by graded claims n and errors e:

| n | e = 0 | e = 1 | e = 1% of n |
|---:|---:|---:|---:|
| 105 (v2) | 96.5% | 94.8% | — |
| 400 | 99.05% | 98.6% | 97.5% |
| 600 | 99.4% | 99.1% | 97.8% |
| 1,000 | 99.6% | 99.4% | 98.2% |

So "99%" means one of: **~400 graded claims with zero errors**, or **~600 with at most one**.
v2 produced 105 graded claims from a 120-item extracted sample of 20 sessions, so v3 needs an
extracted stratum of ~700 items, i.e. roughly 60–80 unseen sessions.

## Labels must be better than the claim
A 99% figure cannot rest on model-only labels whose own error rate is unknown. v3 keeps three
independent model labellers for stage B and adds: (1) every disagreement goes to a person;
(2) a person reviews a random 10% of unanimous labels. If that review finds more than one
wrong label per hundred, the labels are not good enough to grade a 99% claim.

## Metrics, fixed before labelling
- **Verdict accuracy** (the 99% target): exact, and with WEAK counted as SUPPORTED.
- **False certification** and **false accusation**: reported beside it, never folded in.
- **Detection recall and precision**: reported separately. Recall on free-form prose is not
  expected to reach 99% with a pattern matcher, and is not part of the 99% claim.

## Steps (run on the owner's Mac, in the Coherence clone, where the sessions live)
Scripts are on branch `claude/coherence-known-misses`; outputs under `evals/v3/` are gitignored.
```bash
python3 evals/build_corpus_v3.py 70                  # seeded pick of unseen sessions, redacted
python3 evals/extract.py evals/v3/transcripts evals/v3/candidates.jsonl --sample-outside 100
python3 evals/make_pool_v3.py                        # 600 random + 700 extracted + 100 outside
# label: stage A then stage B x3 -> evals/v3/labels-stageA.jsonl, labels-stageB-part*.jsonl
# person reviews every disagreement and 10% of unanimous labels
python3 evals/score_v3.py --wide <wide> --outside-pool <outside> --json evals/v3/score-1.json
```
Score once. Publish aggregates and misses, as for v1 and v2.
