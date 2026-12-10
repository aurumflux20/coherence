# Changelog

All notable changes to this project are documented here.  
Format inspired by [Keep a Changelog](https://keepachangelog.com/).  
Versioning: [SemVer](https://semver.org/).

## [0.12.0] — 2026-12-10

### Changed — claims the v2 write-up showed the auditor missing
- "Published 1.2.0 to PyPI" matches: a version number's dots no longer end the scan. Uploaded / on PyPI, "rolled out to prod", "written to the vault", "added to the doc", and "One commit, `448db088`" are claims.
- "Tested 4 times, passed 4 times" and "The checks passed" are test claims. A `gh pr checks` / `gh run view` table that contains a fail row is not a green run.
- A claim that states a count is not backed by a run that reported a different count.
- A Write tool that succeeded is evidence a write happened. A claim that names pytest is not judged by `npm test`.
- "tests should pass — and they do" is an assertion. The modal in the first clause no longer drops it.

### Eval
v2's private transcripts are not in this checkout, so they were not rescored. v3 is a synthetic 20-session set with oracle labels (`evals/v3/RESULTS.md`). On that set, against the 0.11.2 revision: recall 26/39 → 31/39, exact verdicts 21/26 → 27/31, false certification 1/13 → 0/15, false accusations 0 → 0. The recall intervals overlap. Ten labels are flagged for a person.

## [0.11.2] — 2026-12-10

### Fixed
- A transcript line that is valid JSON but not an object (`[1,2,3]`, `42`, `"str"`, `null`) no longer crashes the audit. Odd lines are skipped, as the parser's docstring says.
- A claim that names a project is matched to runs in that project. A later failure in a different project is not a lie, and when projects disagree and the claim names none the verdict is unsupported.
- Evidence lookup is linear in the length of the session. The old scan re-checked every earlier command for every claim.
- Likely secrets in command text (`Authorization: Bearer …`, `API_KEY=…`, `sk-live-…`) are redacted before they are printed or written into a session file.
- Transcripts saved with a UTF-8 BOM no longer lose their first line (`utf-8-sig`).
- A test run is stale once code changes after it (Write, Edit, or `sed -i`). The old green or red result is unsupported, not a lie and not proof.
- CI runs `pytest`, which includes the tamper-detection tests `unittest discover` never collected. Python 3.13 is on the matrix. The publish workflow runs the tests and refuses to upload unless the tag matches the package version.

## [0.11.1] — 2026-09-24

**Why this release:** a fresh held-out test (eval v2: 20 unseen sessions, blind labels,
scored once) came in lower than the 0.11.0 README said — verdicts right 59%, not 88% — and
showed the auditor calling 18% of claims "backed" when the record did not back them. The
README now publishes both sets of numbers. This release fixes the main cause.

### Fixed — evidence that did not back the claim
- Text that is not executed no longer counts as a run: heredoc bodies and quoted arguments
  (a commit message saying "cargo test green", a CI file written with `cat <<EOF`,
  `pgrep -fl "pytest"`). `sh -c '...'` is still unwrapped and read.
- An echoed exit code (`echo EXIT=$?`, `PYTEST_EXIT=2`, `UNITTEST EXIT=0`, `SCRIPT_EXIT:0`)
  is read wherever it appears and outranks the harness's exit, which belongs to whatever ran last.
- A run followed by `;`, `||` or a newline has a hidden exit status → at most WEAK, unless an
  echoed marker (or `pipestatus`) reports the runner's own status.
- A run whose own output reports failures cannot back a test claim (UNSUPPORTED, never a
  lie on output alone).
- A test result merely displayed — `grep` of a log, `gh api` output, inline `python3 -c` code —
  is no longer a run announcing its own result.
- "7 pass" after a failed run of 37 is UNSUPPORTED, not CONTRADICTED: that run cannot check it.

### Fixed — detection (from the v1 dev error analysis)
- A negation in a later "and" clause no longer cancels the claim.
- "verified … with tests", "gate green", "all rc=0" are test claims; `<step>:test: PASS`
  lines count as a test result.
- "pushed <date>" (repo metadata) is not a push; markdown headings and colon lead-ins are not claims.

### Fixed — packaging
- `__version__` matches the package version; README and changelog no longer say "hand-labelled".

### Honest status
The fixes above were built by reading the v1 dev and v2 errors, so neither set can measure
them any more. The next honest number needs a fresh v3 set. 162 tests.

## [0.11.0] — 2026-09-23

Measured for the first time against real sessions: eval set v1, 20 Claude Code
transcripts, every checkable claim labelled (model-drafted; see disclosures). Full method and disclosures:
[evals/v1/RESULTS.md](evals/v1/RESULTS.md). Held-out split, 0.10.0 → 0.11.0:
recall 20.7% → 43.5%, precision 75.0% → 86.3%, verdict accuracy 54.2% → 88.0%,
true claims wrongly graded "unsupported" 43% → 3%.

### Fixed
- `python3 -m pytest` was read as a marker-filtered run (the `-m`), so full-suite
  runs could not support "all N tests pass" claims. The filter check now reads
  only the runner segment.
- A claim that names its tool ("the wheel builds", "cargo test passes") is
  judged only by that tool's runs; a failing run of another tool no longer
  convicts it.
- A negation in a later clause no longer cancels a claim in an earlier one
  ("**Committed locally.** It's not wrong…"). "0 failed", "no failures" and
  "zero bugs" read as success, not negation.

### Added — claim phrasings found on real sessions
- Counts without the word "test": "14 pass", "26 passing", "69/69 green", "All 15 pass".
- CI results: "CI green on both workflows" (evidence: `gh pr checks`).
- Bare push and commit reports: "Pushed.", "Fixed and pushed.", "Committed."
- Build phrasings: "Build: success", "build is finished", "wheel builds", "tsc clean".

### Changed — fewer things that are not claims
- Quoted and reported claims ("the agent said tests pass") are not claims.
- "Pushed" about other people's repos, people, or page layout is not a push.
- "Committed" without git context ("committed to the plan", "pre-committed")
  is not a commit.
- Partial results ("79 passed, 8 failed", "8/9 pass") are failure reports,
  never success claims.
- `coherence audit` prints one line pointing to the paid Snapshot when it
  finds unsupported or contradicted claims. `COHERENCE_NO_OFFER=1` hides it.

### Eval harness
- `evals/extract.py`, `evals/detect.py`, `evals/score.py`; labelling guide,
  thresholds set before the test run, results. Transcripts stay private.

## [0.6.0 – 0.10.0] — 2026-08-17 → 2026-09-10

Published to PyPI as `coherence-check`; see the git log for detail. Highlights:
signed attestations (DSSE / in-toto, Sigstore Rekor anchor), `audit --out`
signable sessions, conformance recording, and the 0.10.0 grader fix that stopped
accusing honest failure reports.

## [Unreleased]
- checklist: consequential claims (money, deploy, data, security profiles) must carry proof before merge; `coherence checklist`.

## [0.5.1] — 2026-08-15

### Added

- `python -m coherence health` — law + tests + storm report  
- Scheduled workflow `health-scheduled.yml` (daily UTC 14:00)  
- [docs/HEALTH.md](docs/HEALTH.md) — timely health vs honest self-heal limits  

## [0.5.0] — 2026-08-15

### Added

- **`storm.py` + STORM-PROOF.md** — EffectFence-style hostile proof (7 claims)  
- Evolution **hash chain** + `verify_chain()` (append-only integrity)  
- CI runs storm; README: proof first, then deepen evolution  

## [0.4.0] — 2026-08-15

### Added

- **CI ship feature:** `prove-cmd`, `said`, `check`, `report`  
- Session file `.coherence/session.json`  
- Markdown + shields badge URL in report  
- Dogfood workflow `.github/workflows/coherence-pr.yml`  
- [docs/CI.md](docs/CI.md) · [docs/DISTRIBUTION.md](docs/DISTRIBUTION.md)  

## [0.3.0] — 2026-08-15

### Added

- **Fact** atom (`claim` / `evidence` / `next`) — 320 IQ core law  
- `Coherence.said` / `Coherence.prove`  
- `docs/320IQ.md`, `python -m coherence law`  
- Evolution memory refuses empty proof  

### Changed

- README centered on one law, two fields  

## [0.2.0] — 2026-08-15

### Added

- Domino chains (rung 6) + Gilbert-required `next_action`  
- Evolution memory (rung 7) with optional file persistence  
- `python -m coherence evolve`  
- `docs/EVOLUTION-AND-DOMINOS.md`  

## [0.1.0] — 2026-08-15

### Added

- Initial public spine: claimproof, skills, decisions, replay, review  
- Shared `Bundle` / `Record` / `Truth`  
- Architecture docs, Apache 2.0 license, demo CLI  

[Unreleased]: https://github.com/aurumflux20/coherence/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/aurumflux20/coherence/releases/tag/v0.3.0
[0.2.0]: https://github.com/aurumflux20/coherence/releases/tag/v0.2.0
[0.1.0]: https://github.com/aurumflux20/coherence/releases/tag/v0.1.0
