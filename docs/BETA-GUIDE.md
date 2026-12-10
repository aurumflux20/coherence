# Coherence beta: try it in 2 minutes, then tell us where it's wrong

Coherence reads your coding agent's session log and checks whether its claims ("all tests pass", "committed", "pushed") are backed by commands that actually ran in that same log. It's deterministic: no model call, no dependencies, and it runs locally. Your transcript never leaves your machine.

**This is an early beta, and the real-session numbers are modest.** On v2 — 20 real sessions, labels drafted by models and not human-reviewed — it finds 13 of 33 real claims (39.4%), 96 of 119 findings are real claims (80.7%), and its verdicts are right 59.0% of the time. Those transcripts were not rescored after later fixes. A synthetic set (v3) scored higher and is not a measurement of real sessions. Both tables, and the older v1 numbers, are in the [README](../README.md#how-accurate-is-it-measured-not-claimed). We'd like your help finding where it's wrong.

## 1. Install and run the demo (about 1 minute)

```bash
pip install coherence-check
coherence audit --demo
```

`pip install` today is the 0.11.1 release. The redaction and verdict changes described below are in this repository and are not in that release.

## 2. Run it on your own session (about 1 minute)

**Claude Code:** sessions are saved as JSONL files under `~/.claude/projects/<project>/`. Pick the newest one:

```bash
ls -t ~/.claude/projects/*/*.jsonl | head -3
coherence audit ~/.claude/projects/<project>/<session-id>.jsonl
```

**Cursor:** transcript support is untested. The parser was written for Claude Code JSONL. If you try a Cursor transcript, please tell us whether it parsed and whether the verdicts made sense. Codex and other agents are untested too. A report that it did not parse is useful.

## 3. Report a wrong verdict

Open a **Wrong verdict report**: https://github.com/aurumflux20/coherence/issues/new/choose

- The claim sentence the agent wrote
- What Coherence said (SUPPORTED / UNSUPPORTED / CONTRADICTED / weak)
- What you think is true, and why (the command and exit code that prove it)
- `coherence --version`

**Redact before you paste:**

- Post only the few lines around the claim, never the whole transcript.
- Replace tokens, API keys, passwords, and `.env` values with `[REDACTED]`.
- Swap out private repo names, paths, hostnames, and emails.
- If you can't share it safely, just describe it. That still helps.

In this repository, likely secrets in command text are redacted before a report is printed or saved: `Authorization: Bearer …`, assignments whose names look like `API_KEY`, `TOKEN`, `SECRET`, or `PASSWORD`, and token shapes such as `sk-live-…`. That is a pattern, not a guarantee, and the 0.11.1 package on PyPI does not do it.
