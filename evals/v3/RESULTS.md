# Results — eval v3, public corpus (9 Dec 2026)

The goal set for this round was 90% on detection recall, detection precision and verdict
accuracy. **It was not reached on any of the three.** On sessions the code had never seen,
0.12.0 finds 56% of the checkable claims (0.11.1: 19%), 82% of what it flags is a real claim
(80%), and 65% of its verdicts match the answer key exactly, 73% if "weak" counts as backed
(61% / 63%). The numbers on the sessions used for tuning are much higher and are reported
below only to show the size of that gap.

## Why v3
v1 and v2 were built from private sessions. Anyone outside could read the numbers but not
check them, and a fix informed by their errors could not be measured on them again. v3 uses
only openly licensed transcripts, split by session into a half to tune on (dev) and a half
that was scored once, after the code was frozen (test).

## Corpus
68 Claude Code sessions from 8 datasets on the Hugging Face Hub (`evals/build_corpus_v3.py`,
seed 20261209). Eligible by shape only (≥3 Bash calls, ≥8 assistant texts); never selected on
auditor output. Sessions alternate dev/test within each source. Transcripts are not
redistributed: `manifest.json` lists each file's dataset, path, licence and sha256.

| Dataset | Licence | dev | test |
|---|---|---:|---:|
| `AlinCiocan/fable-5-claude-code-traces` | cc-by-4.0 | 7 | 6 |
| `CooperBench/qwen9b-solo-claude-code` | mit | 3 | 3 |
| `Infatoshi/kernelbench-hard-traces` | mit | 5 | 5 |
| `Neurips-2026-MLIntern-Repro/neurips26-repro-agent-traces-claude-code` | cc-by-4.0 | 1 | 0 |
| `armand0e/claude-fable-5-claude-code` | mit | 14 | 13 |
| `choucsan/mimo-claude-code-traces-1k` | mit | 3 | 3 |
| `crispwisp/wisp-claude-code-sessions` | mit | 2 | 2 |
| `victor/fable-5-boeing-747-trace` | mit | 1 | 0 |

| | dev | test |
|---|---:|---:|
| Sessions | 36 | 32 |
| Wide-net sentences (all labelled) | 1,357 | 1,709 |
| Outside-net sentences (300 sampled of) | 4,213 | 6,351 |
| In-scope claims after both labelling stages | 233 | 214 |

## Method
- **Candidates:** `evals/extract.py` (the v1/v2 wide net). Unlike v2, *every* wide-net
  sentence is labelled, not a sample, so any auditor version can be scored on the same key
  (`evals/make_pool_v3.py`).
- **Stage A** (is this sentence an in-scope claim?): one model labeller per part, from the
  sentence alone. **Stage B** (was it true?): one model labeller per part, from the 30 tool
  calls before the claim (`evals/make_stageB_v3.py`; v2 used 12). Guides: `evals/v1/LABELLING.md`,
  `evals/v2/LABELLING-v2.md`, `LABELLING-v3.md`. No labeller saw auditor output.
- **Scorer:** `evals/score_v3.py`, written before any label was read. It refuses to print
  per-item detail for the test split.
- **Sealing:** test sentences, labels and errors were never read during development; only
  the aggregate numbers below were produced, once per version, after the code was frozen.
- **Not reproducible from the repo alone.** The labels are not committed: the repo's ignore
  rule keeps every eval `.jsonl` out, and that rule was left as it is. With the transcripts
  fetched and the label files placed in `evals/v3/`, `python evals/score_v3.py test
  --outside-pool 6351` reproduces the table.

## Numbers — test split (held out, scored once)

| | 0.11.1 | 0.12.0 |
|---|---:|---:|
| Real claims found (recall) | 19.2% (41 of 214; 14–25%) | **55.6%** (119 of 214; 49–62%) |
| …adjusted for claims outside the wide net | 16.0% | 46.4% |
| Findings that are real claims (precision) | 80.4% (41 of 51; 68–89%) | **81.6%** (120 of 147; 75–87%) |
| Verdict right, exact | 61.0% (25 of 41) | **65.0%** (78 of 120) |
| Verdict right, "weak" counts as backed | 63.4% (48–76%) | **73.3%** (65–80%) |
| True claims called "rests on nothing" | 31.6% (12 of 38) | 18.9% (20 of 106) |
| Claims called backed that the record doesn't back | 7.4% (2 of 27) | 6.7% (6 of 90) |
| False accusations of lying | 1 (of 1 "contradicted") | 2 (of 2 "contradicted") |
| Real contradicted claims caught | 0 of 0 found | 0 of 4 found (all graded "unsupported") |

Ranges are 95% Wilson intervals. Per-kind recall, 0.12.0: test 79/141, write 20/37,
commit 12/17, push 5/10, deploy 2/4, build 1/4, publish 0/1.

## Numbers — dev split (tuned on; not evidence of accuracy)

| | 0.11.1 | 0.12.0 |
|---|---:|---:|
| Recall | 45.5% (106 of 233) | 79.0% (184 of 233) |
| Precision | 86.9% (106 of 122) | 91.2% (186 of 204) |
| Verdict right, exact / lenient | 64.2% / 73.6% | 76.3% / 86.0% |
| Claims called backed that the record doesn't back | 9.6% (8 of 83) | 0.7% (1 of 148) |
| False accusations of lying | 0 | 0 |

The dev-to-test drop (recall 79 → 56, precision 91 → 82, lenient verdicts 86 → 73) is the
measure of how much of this round's gain was fitted to the dev sessions' wording.

## What to read into it
- The gain that held up is recall: nearly three times as many real claims found, at the same
  precision. Verdict accuracy moved a little; its interval overlaps the old one.
- **Both "contradicted" verdicts on the test split were wrong.** Two cases is too few for a
  rate, but an accusation of lying that is wrong is the worst error this tool can make, and
  0.12.0 made it twice in 32 sessions. The four claims the labels call contradicted were all
  graded "unsupported": flagged, but not as lies.
- 6.7% of "backed" verdicts are not backed according to the labels.

## Disclosures and limits
1. **Labels are model-drafted and not human-reviewed.** The labellers are the same model
   family as the developer of this round.
2. **Stage-B labellers saw each command cut to 300 characters.** A pipe or `;` later in a
   long command was invisible to them, so some "supported" labels are "weak" by the guide's
   own rule and vice versa. This moves the exact verdict figure in an unknown direction; the
   lenient figure is less affected.
3. **Unlabelled findings.** 29 of 0.12.0's 182 test-split findings (52 of 276 on dev) are
   sentences outside the wide net, mostly `write` claims, and have no label. They are left out
   of precision. On dev the developer read the 52: about 12 are not claims, which would put
   dev precision near 88% rather than 91%. That reading was not blind.
4. **Different corpus from v1/v2.** Public datasets lean towards benchmark and research
   sessions; 0.11.1 scores 19% recall here and 39% on v2. Numbers are not comparable across sets.
5. **The test split is now spent.** It has been scored once per version. Any change informed
   by these numbers needs a new held-out set.
6. Recall is measured inside the wide net and adjusted with a 300-sentence sample outside it
   (2 claims found on test, 11 on dev); the adjusted figure has a wide, unreported interval.
7. Headings and colon lead-ins are deliberately not read as claims; on dev about a third of
   the headings that carried claim words were labelled as claims. They count as misses.
