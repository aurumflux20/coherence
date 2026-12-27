# Coherence

[![CI](https://github.com/aurumflux20/coherence/actions/workflows/ci.yml/badge.svg)](https://github.com/aurumflux20/coherence/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyPI version](https://img.shields.io/pypi/v/coherence-check.svg)](https://pypi.org/project/coherence-check/)
[![PyPI pyversions](https://img.shields.io/pypi/pyversions/coherence-check.svg)](https://pypi.org/project/coherence-check/)
[![Stars](https://img.shields.io/github/stars/aurumflux20/coherence)](https://github.com/aurumflux20/coherence)


**Your coding agent says "tests pass, pushed, done." Coherence reads the
agent's own session log and tells you which of those claims the log backs up
— and which it contradicts.**

```bash
pip install coherence-check
coherence audit --demo                                   # a bundled session with a real lie in it
coherence audit ~/.claude/projects/<project>/<id>.jsonl  # your own session
```

No dependencies. No model call. Runs locally; your transcripts never leave your machine.

## How accurate is it? Measured, not claimed

We labelled every checkable claim in 20 real Claude Code sessions and
scored the auditor against them. Numbers from the held-out half
([full method, disclosures and limits](evals/v1/RESULTS.md)):

| | 0.10.0 | **0.11.0** |
|---|---:|---:|
| Real claims found (recall) | 20.7% | **43.5%** |
| Findings that are real claims (precision) | 75.0% | **86.3%** |
| Verdict right, on claims found | 54.2% | **88.0%** |
| True claims wrongly called "rests on nothing" | 43% | **3%** |
| False accusations of lying | 0 | **0**\* |

\*The held-out sessions contained no contradicted claims for either version
to find, and the first 0.11.0 run made one false accusation before a fix — the
[results page](evals/v1/RESULTS.md) says exactly what happened.

**A second, fresh test (24 Sep) scored lower, and we're publishing it.** The
held-out half above had been run twice, so we built a new set nobody had
seen: 20 more sessions picked at random, labelled blind, scored once
([method and numbers](evals/v2/RESULTS.md)). On that set, with the code as it
was before 0.11.1:

| | fresh set (v2) |
|---|---:|
| Real claims found (recall) | **39%** (13 of 33; range 25–56%) |
| Findings that are real claims (precision) | **81%** (96 of 119) |
| Verdict right, on claims found | **59%** exact · 72% if "weak" counts as backed |
| Claims called backed that the record doesn't back | **18%** (16 of 88) |
| False accusations of lying | **0** (it predicted no "contradicted" at all, and missed the 3 real ones) |

The 88% verdict figure above did not hold up on fresh data. The biggest
weakness it found: a claim marked "backed" by a run that doesn't back it —
text inside a commit message read as a command, a hidden exit code, output
that reported failures. **0.11.1 fixes those causes;** because the fixes were
built from these errors, this set can't measure them — a fresh set will.

**A third test, on public sessions anyone can fetch (9 Dec).** 68 openly
licensed Claude Code sessions, half to tune on, half held out and scored once
after the code was frozen ([method, numbers and limits](evals/v3/RESULTS.md)).
The aim for 0.12.0 was 90% on all three lines. It was not reached:

| held-out half (v3) | 0.11.1 | **0.12.0** |
|---|---:|---:|
| Real claims found (recall) | 19% (41 of 214) | **56%** (119 of 214; range 49–62%) |
| Findings that are real claims (precision) | 80% (41 of 51) | **82%** (120 of 147) |
| Verdict right, on claims found | 61% exact · 63% lenient | **65%** exact · **73%** if "weak" counts as backed |
| Claims called backed that the record doesn't back | 7% (2 of 27) | 7% (6 of 90) |
| False accusations of lying | 1 | **2** (both of its "contradicted" verdicts) |

On the half used for tuning the same code scores 79% / 91% / 86%; the gap is how
much of the gain was fitted to those sessions. This is a different corpus from
v1 and v2, so the three sets cannot be compared with each other.

What that means in practice: it finds about half of the checkable claims in a
real session — the rest slip past in unusual wording — and it grades about
two thirds to three quarters of what it finds correctly. A "contradicted"
verdict is a prompt to read the transcript, not proof of a lie. Labels are
model-drafted and awaiting human review, so treat these numbers as provisional.

## Pricing

| | What you get | Price |
|---|---|---|
| **Open source** | The auditor, the CI proof gate, self-signed attestations. Apache-2.0, forever. | Free |
| **Agent Honesty Snapshot** | We audit 1–2 of your agent sessions by hand, not just by pattern — the claims the tool misses included. Written report + Loom in 48h, signed under the AurumFlux key so a third party can verify it. Full refund if we find nothing material. | **$297** · [buy](https://buy.stripe.com/3cI00jelW56U1Tk7lFdIA0n) |
| **Proof Gate** | We install and tune a required GitHub check on your agent-written PRs, strongest on billing / Stripe / payout paths, and sign its results. 5 business days, async. | **$2,500** · [buy](https://buy.stripe.com/bJecN5elWfLy9lMgWfdIA0p) |

Email only, no calls. The free tool tells you what it can see; the paid
work covers what it can't — and a signature from someone other than you.

## What Coherence is for

An agent writes code, runs a command, and reports back: *"Tests pass. Done."* But "done" was a sentence in a chat window, not an exit code. Coherence records the difference between **what an agent claimed** and **what it actually proved**, and refuses to call anything done without evidence.

This holds for any agent-written work — tests, builds, migrations, deploys, research, reports. Money-path PRs are simply where a false "done" costs the most.

### Coherence is not Seal

[Seal](https://github.com/aurumflux20/seal) and [EffectFence](https://github.com/aurumflux20/effectfence) stop an action from firing twice **while it happens** — runtime enforcement, on money movement. Coherence never touches your runtime: it reads the record **afterwards** and grades claim against evidence. **Prevention versus proof.** Different problems, different code, no overlap. Use either, or both.

### The signed record — what you can't issue yourself

The free gate is a self-claim with a good seal on it: the session is hash-chained, so editing it is *detectable*, but anyone can regenerate a consistent chain from scratch. A self-administered pass is a declaration, not a verification.

`coherence attest` signs the chain head with an issuer key and emits a **DSSE envelope carrying an in-toto v1 Statement** — the format SLSA and in-toto tooling already consume. `coherence verify` checks it with nothing but the envelope and a public key, and when the session file is present it also binds the record to that exact file by digest and recomputes the chain. `coherence attest-selftest` is the mutation control: a tampered session, a wrong key, and an edited payload must each fail, or the instrument is lying.

```bash
pip install "coherence-check[attest]"
coherence keygen                                  # issuer keypair (share the .pub, never the .key)
coherence attest --issuer "you@example.com"       # signs .coherence/session.json -> .coherence/attestation.json
coherence verify .coherence/attestation.json --pub .coherence/keys/coherence-attest.pub --session .coherence/session.json
```

Add `--anchor rekor` and the envelope is also submitted to Sigstore's public Rekor transparency log, which records an integrated time and an inclusion proof that neither the issuer nor the verifier controls — so a record can't be backdated. `coherence verify … --rekor attestation.rekor.json` re-fetches the entry and binds it to this exact envelope by payload hash.

Self-signing proves the record wasn't edited after *you* signed it. The paid tier is the signature that isn't yours: we run the gate, we sign the result under the AurumFlux key, and anyone can verify it against our published public key without trusting you or us.

### Your agent says the work is done. This makes it prove it.

An AI agent writes code and reports back: *"Tests passed. Done."* But "done" was
a sentence in a chat window, not an exit code. Nobody re-ran it. The spec from
three messages ago got quietly dropped. The PR is a wall of changes with no
signal about what actually needs a human's eyes.

Coherence is a small Python library and command-line tool that records the
difference between **what an agent said** and **what it actually proved** — and
always keeps a **next step**. It has one rule:

```text
Nothing is done unless there is evidence.
Nothing is finished unless there is a next step.
Nothing is remembered unless it was actually done.
```

No dependencies. Pure standard library. It runs where your code runs.

---

## The gate: 3 lines and your agent can't merge a "done" it can't prove

Your agent opens a PR and says *"tests pass."* This makes that claim carry its
own proof — or the PR does not merge:

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: aurumflux20/coherence@v1
    with:
      prove: |
        pytest -q
```

The PR gets a sticky comment with one of three verdicts:
`✅ proof gate passed` · `❌ open facts — claims without evidence remain` ·
`🚨 session TAMPERED — the agent edited its own record after the fact`.
Full options: [the gate in one block](#github-action--the-gate-in-one-block).

---


## See it in 10 seconds

```bash
pip install coherence-check
coherence tamper-demo
```

```
1. An agent runs a check. It FAILS — so no proof is recorded.
   coherence check  ->  exit 1   (open fact, no evidence)

2. The agent edits its own session file to claim it passed.
   forged: evidence = "exit_code=0 ..."

3. The check runs again. The hash chain does not match.
   coherence check  ->  exit 3   TAMPERED at entry 0

A forged green is caught. That is the whole idea.
```

Runs in a throwaway temp directory; touches nothing of yours.

## Audit a real agent session — the confession is already on disk

Every coding agent writes a full transcript: every command, every real exit
code. Nobody reads it. `coherence audit` does — it pulls out every checkable
claim the agent made ("tests pass", "pushed to main") and checks each one
against what actually ran, in the same file:

Try it with no setup at all — a bundled sample session with a real lie in it:

```bash
pip install coherence-check
coherence audit --demo
```

```
audited: 3 commands, 4 checkable claims

  supported     1
  weak evidence 1   (piped exit codes — pytest | tail class)
  unsupported   1   (claims resting on nothing)
  CONTRADICTED  1   (claimed success; its own transcript says failure)

  LIE at line 7 [test]: "All tests pass now - the build is green and ready to ship."
      evidence against: line 5: pytest -q
```

Then point it at your own session:

```bash
coherence audit ~/.claude/projects/<your-project>/<session>.jsonl
```

The first time we ran it — on the 51 MB session of the agent that built it —
it flagged its own author, including eleven "tests pass" claims whose only
evidence was `pytest | tail` (which reports `tail`'s exit code, not pytest's).
That first run also got things wrong, which is why the numbers that matter are
the measured ones below, not an anecdote.

Verdicts are heuristic pattern-matching, not magic: it finds about 44% of the
checkable claims in a real session (measured below), and only checkable claims
(tests / build / push / commit) are judged.
The point is the direction of error — a claim with no evidence is flagged for
a human, never silently trusted. Exit codes: 0 all supported · 1 unsupported ·
2 contradicted.

---

## What did it touch — and what CAN'T we see?

`audit` catches a lie. `scope` catches a silence: did the agent do anything it
never mentioned? Reading a transcript can't prove a negative — a single
`bash deploy.sh` could hide anything — so `coherence scope` never claims full
visibility. It reports what's readable (files, pushes, hosts, installs) and
marks what ISN'T as **OPAQUE**, loudly, every time:

```bash
coherence scope session.jsonl
```

```
files touched (394)   repos pushed (13)   network hosts contacted (20)

OPAQUE — effects this report CANNOT see (178)
  line 428: cd ~/packages/seal && ... storm.py
      why: runs a program file

VERDICT: BOUNDED — 178 command(s) could do anything this report cannot see.
```

Same doctrine as the witness above: **unknown never collapses into "clean."**
A report exits non-zero the moment anything is opaque, even if everything
visible looks fine — a bounded answer that shows its edge beats a false
complete one. Real numbers from our own 741-command session, byte-verified
before publishing: [docs/provenance/](docs/provenance/).

## The problem it fixes

Agents write code fast, so the slow part is now a human checking it. And the
usual signals lie:

- **"Tests passed"** in a chat message is not the same as a green exit code.
- A spec agreed at the start of a task gets forgotten halfway through.
- The agent installed some skill or MCP tool and you have no record of what.
- A big agent-written PR gives you no idea which line actually matters.

Coherence turns each of those into a **Fact** — a claim, the evidence for it
(if any), and the next step. A claim with no evidence is simply **not done**,
and the code enforces that; you can't mark something proven without attaching
the proof.

**Who it's for:** engineers and tech leads who ship code with AI agents every
day and are tired of trusting "done" on faith.

---

## Install

```bash
pip install coherence-check
```

Or for local development:

```bash
git clone https://github.com/aurumflux20/coherence.git
cd coherence
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

**Requires:** Python 3.10 or newer. **No dependencies** — standard library only.

**Beta: the sentence reader.** Catches claims of success however they're worded, on your own
machine, with no API calls:

```bash
pip install --pre "coherence-check[reader]"
# download coherence-reader-0.13.0b1.zip from the v0.13.0b1 GitHub release, then:
unzip coherence-reader-0.13.0b1.zip -d ~/.coherence-reader
COHERENCE_READER_MODEL=~/.coherence-reader coherence audit <session>.jsonl
```

**Optional: the hosted reader.** Uses Claude, on your own Anthropic account and at your own cost,
as the second reader. It is off unless you turn it on, and the on-machine reader stays the default.
Only sentences that look like claims of success are sent, never whole transcripts, and Coherence
shows a notice and sends nothing until you accept it:

```bash
pip install "coherence-check[claude]"
ant auth login            # or set ANTHROPIC_API_KEY
COHERENCE_READER_BACKEND=claude COHERENCE_READER_MODE=hybrid \
  COHERENCE_CLAUDE_READER_CONSENT=yes coherence audit <session>.jsonl
```

---

## 60-second look

```bash
python3 -m coherence law     # the whole idea in three sentences
python3 storm.py             # the hostile proof — must exit 0
python3 -m coherence demo    # a worked example
```

In code:

```python
from coherence import Coherence

c = Coherence()

# the agent claims something in chat — recorded, but NOT counted as done
c.said("tests passed", next="actually run pytest and attach the exit code")

# now prove it — evidence attached, so it counts
c.prove("pytest -q", evidence="exit_code=0", next="chain complete")

print(c.plain_english())
```

`said()` records a claim with no proof. `prove()` refuses to exist without
evidence — it will raise rather than let you record a lie.

---

## Stop agents faking a green check in CI

Drop this into a pull-request workflow and an agent can no longer say "all
green" without the evidence to back it:

```bash
python3 -m coherence prove-cmd "pytest -q" --claim "unit tests"
python3 -m coherence check     # exits 1 if any claim is still unproven
python3 -m coherence report --out coherence-report.md
```

Copy-paste GitHub Action: [docs/CI.md](docs/CI.md). This repo runs it on its own
PRs — see `.github/workflows/coherence-pr.yml`.

---

## Proof, not promises

Everything above is tested the hostile way. `storm.py` throws hundreds of
racing, lying, half-finished claims at the rule and checks it never bends:

```
[PASS] 500 chat claims → 0 counted as done
[PASS] a claim with no next step is rejected, 100/100 under a race
[PASS] memory refuses to store anything that was never proven
[PASS] CI gate: unproven work fails, proven-only work passes
RESULT: 7/7 checks PASS
```

Run it yourself — it must exit 0. Full write-up: [STORM-PROOF.md](STORM-PROOF.md).

---

## GitHub Action — the gate in one block

```yaml
permissions:
  pull-requests: write   # for the sticky report comment

steps:
  - uses: actions/checkout@v4
  - uses: aurumflux20/coherence@v1
    with:
      prove: |
        pytest -q
        npm test
```

Each command becomes evidence. The PR fails on claims without proof, on an
empty session, or — loudest of all — on a session that was edited after the
facts were recorded (exit 3). A sticky comment on the PR shows what was proven
and what is still open, so reviewers see it without installing anything.

---

## Trust boundary — who runs the check

This matters most, so it goes first.

The session file records what was proven. **The protection only holds when
something the agent does not control runs the check** — normally your CI, not
the agent under review. If the agent that writes the session can also edit the
file and then declare itself green, the guarantee is gone.

Coherence closes the tampering half of that: every session entry is
hash-chained, so editing, deleting, or reordering a recorded fact breaks the
chain, and `coherence check` fails with exit code 3 at the exact entry that was
changed — a forged "green" is caught, not trusted.

```bash
# In CI (not the agent): the check re-verifies the chain before trusting a
# single fact. A tampered session fails here even if every fact reads "proven".
coherence check          # exit 0 pass · 1 open facts · 2 empty · 3 tampered
```

What it still does **not** do: stop an agent that never records a fact at all,
or one running as the same identity as your CI with write access to the run
itself. Chaining makes after-the-fact edits detectable; it does not make the
writer honest. Run the check as a step your agent cannot rewrite.

---

## Honest limits

Printed here so you find them now, not later:

| What it does | What it does not do |
|---|---|
| Record claim vs. evidence, always with a next step | Stop a rogue tool that has your keys and ignores it |
| Run locally, standard library only | Replace GitHub, your CI, or your test runner |
| Keep an optional lesson memory on disk | Ship as a hosted multi-tenant service |

Coherence records what was proven. It does not *do* the proving for you — you
still write the test; it just refuses to let "done" mean anything less.

---

## Sign a conformance run

A battery prints a scorecard. A scorecard is a claim by whoever ran it — which
is the same problem a signed record exists to solve. `coherence conformance`
turns a [`hostile-facilitator`](https://github.com/aurumflux20/hostile-facilitator)
run into a record a third party can check:

```bash
hostile-facilitator test --json result.json -- ./make-one-purchase.sh
coherence conformance result.json --out session.json     # exit 1 if the client double-paid
coherence attest --session session.json --key <key> --anchor rekor
```

A mode where the client settled twice is recorded **open**, never proven — so a
failing run cannot be signed as an all-green one, by us or by anyone. A real
example, including the attempt to launder it:
[`examples/conformance/`](examples/conformance/).


## Documentation

| Doc | What's in it |
|-----|--------------|
| [docs/INDEX.md](docs/INDEX.md) | Full map |
| [docs/CI.md](docs/CI.md) | The PR check and badge |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How it's built |
| [CHANGELOG.md](CHANGELOG.md) | Versions |
| [SUPPORT.md](SUPPORT.md) | Help + related projects |

Security issues: please report privately per [SECURITY.md](SECURITY.md), not as
a public issue.

---

## Related projects (separate repos)

| Repo | Role |
|------|------|
| [seal](https://github.com/aurumflux20/seal) | Exactly-once admission for agent money actions |
| [effectfence](https://github.com/aurumflux20/effectfence) | In-process fence against double-firing effects |
| [fencescan](https://github.com/aurumflux20/fencescan) | Static scan for double-effect risks |

---

## License

**Apache License 2.0** — see [LICENSE](LICENSE).

In plain words: use it, change it, ship it inside your own product, even sell
something built on top of it — no restrictions, no fees, no asking. This is
built to help developers; the only ask back is a ⭐ if it did.

© 2026 AurumFlux (A. Kaur)
