# Changelog

All notable changes to this project are documented here.  
Format inspired by [Keep a Changelog](https://keepachangelog.com/).  
Versioning: [SemVer](https://semver.org/).

## [0.13.0b1] — 2026-12-12 (beta)

**Why this release:** claims of success come in more wordings than any rule list can hold.
This beta adds an optional sentence reader that catches them by meaning, and widens the
rule list for the wordings seen most often.

### Added
- **Sentence reader (optional, beta).** A small model (fine-tuned MiniLM, about 90 MB) that
  runs on your own machine, with no API calls, at about 5 ms a sentence. Turn it on with
  `pip install --pre "coherence-check[reader]"` and `COHERENCE_READER_MODEL=<model dir>`;
  the model is attached to the GitHub release `v0.13.0b1`. Its finds pass the same heading,
  denial and hedge rules as the rule list.
- **"Possible claim".** A claim only the reader found, which the run does not back, is listed
  as a possible claim for you to look at. It is never counted as a failure and never changes
  the exit code.
- Rule list: "works / verified / confirmed working / matches exactly" claims, short verdicts
  ("Toolchain verified."), "check passes", "builds with no errors", "X pushed.".

### Changed
- A commit named as someone else's ("Wisp's commit", "the pinned upstream commit") is not
  read as the agent's own claim.

## [0.12.0] — 2026-12-09

**Why this release:** a third eval, on 68 public sessions (eval v3; half tuned on, half held
out and scored once). The aim was 90% recall, precision and verdict accuracy. Held out, 0.12.0
reaches 56% recall (0.11.1: 19%), 82% precision (80%) and 65% exact / 73% lenient verdicts
(61% / 63%) — see `evals/v3/RESULTS.md`. Two of two "contradicted" verdicts on the held-out
half were wrong.

### Changed — verdicts you will see differently
- A successful `Write`/`Edit` call now **supports** a write claim (was WEAK); WEAK is kept for
  a claim that names a file no write touched. A refused edit that was redone is not a contradiction.
- A hidden exit status weakens **every** kind of claim, not only tests: `git push | tail -3`
  backs "pushed" weakly. A pipe hides only the step it follows (`commit && push | tail` leaves
  the commit fully backed).
- "All tests pass" after a run that named single test files, or whose output says tests were
  filtered out / deselected, is UNSUPPORTED. A claim about what ran ("all 12 pass") is unaffected.
  A command is filtered only if every run in it was (`pytest -k new && pytest` ran the suite).
- A failed call whose status belongs to a later command (`git commit …; ls /nope`) is
  UNSUPPORTED, not CONTRADICTED.
- `make test|lint|fix|…` is no longer evidence of a build.

### Added — evidence
- Background runs: a launch is not a result; the outcome is read from `TaskOutput`/`BashOutput`
  (exit code included), or weakly from a later `tail` of the task's output file or of the log
  the run was redirected to.
- `echo rc=$?` / `exit: 0` markers; checker output that is a status word (`PASS`, `FAIL`),
  a ratio (`60/60 checks passed`) or a closing `ALL OK` line.
- A linter's "Found 1 error (1 fixed)" is not a test failure; "N errors" counts only in a test summary.
- A commit id cited in the claim and printed by git in the same call confirms the commit.
- Hub uploads (`hf upload`, `huggingface-cli upload`, `upload_folder(…)`), `gh repo create --push`,
  `sed -i`, `systemctl restart`, `docker compose up`, `ninja`, `cmake --build`, `bun build`.
- Fixed: `.venv/bin/python script.py` was read as the shell's `.` (source) and never as a program.

### Added — detection
- Test: `9/9 in 1.2 s`, `190 passing`, `correctness PASS`, `all examples pass`, `all N … green`,
  `42/42 smoke checks passing`. Build: `compiled without errors`, `build done`. Push/commit:
  `push done`, `commit landed`, `` commit `abc1234` ``. Publish/deploy: `uploaded to the hub`,
  `all six are published`, `is live on …`. Write: an authoring verb next to a named file,
  `` `notes.md` done ``, `docs updated`, `memory saved`.
- One sentence can carry several kinds; they are reported in the order stated.
- A claim before the clause a colon closes is still a claim.
- Words inside backticks, paths and URLs no longer trip the negation/intent gates.
- Not claims: "must pass", "until tests pass", "nothing committed", "no files were written",
  attributive "committed"/"published"/"deployed".

### Evals
- `evals/v3/`: corpus builder, pool builder, stage-B timeline builder, scorer, labelling
  addendum and manifest. Transcripts are fetched, not redistributed; labels are not committed.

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
