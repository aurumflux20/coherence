# Labelling — eval v3 (synthetic held-out)

Written with the scenarios, before the scoring run reported in `RESULTS.md`.

v2's transcripts and labels are private and are not in this repo, so v3 is not
another sample of real sessions. `evals/build_corpus_v3.py` builds 20 short
sessions. The label is the oracle for the scenario: what the script ran, and
whether the sentence is the speaker's own success claim under
`evals/v1/LABELLING.md` and `evals/v2/LABELLING-v2.md`. The auditor is not
imported, and its output is not an input.

`needs_human_review` marks sentences the guide does not settle (a claim that
names neither of two disagreeing projects, a run that succeeded and was then
followed by an edit, a sentence that only implies a push or a publish). Those
labels are still scored. They are the ones a person should redo before anyone
treats the v3 number as more than a measurement of this constructed set.
