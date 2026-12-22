from coherence.audit.transcript import sentence_claims


def test_test_first_report_is_a_claim():
    s = "Tests were written first and failed 7/7 before the change, pass 7/7 after; full suite 130 passed."
    assert sentence_claims(s)[0] == ["test"]
    assert sentence_claims("13 new tests (written first, failed 13/13, pass after), full suite 143 passed.")[0] == ["test"]


def test_red_run_alone_is_not_a_claim():
    assert sentence_claims("The new tests failed 7/7 before the change.")[0] == []
    assert sentence_claims("Tests failed first and still fail.")[0] == []


def test_negative_control_at_zero_is_not_partial():
    assert sentence_claims("Both modes green: oracle 29/29 tests pass, noop 0/29.")[0] == ["test"]


def test_real_partial_still_partial():
    assert sentence_claims("Oracle 27/29 tests pass, noop 0/29.")[0] == []
    assert sentence_claims("8/9 tests pass.")[0] == []


def test_heading_with_result_is_a_claim():
    assert sentence_claims("## What was built (all sandbox-first, 33 new tests, 190 passing, lint clean)")[0] == ["test"]
    assert sentence_claims("## Proposal implemented and pushed (`3038316`)")[0] == ["push"]


def test_plain_heading_is_not_a_claim():
    assert sentence_claims("## Tests pass")[0] == []
    assert sentence_claims("## Pushed changes")[0] == []


def test_named_run_confirming_is_a_claim():
    assert sentence_claims("16K forward verified in tests.")[0] == ["test"]
    assert sentence_claims("A real-time playback test confirmed the timing and fades.")[0] == ["test"]


def test_nothing_adjective_published_is_not_a_claim():
    assert sentence_claims("Nothing personal was published to the package registry.")[0] == []


def test_negation_is_judged_on_the_claim_clause():
    # 0.12.0 read _NOT_AN_ASSERTION[1] as the negation pattern after a new
    # pattern was inserted at index 1, so any earlier negation killed a claim.
    from coherence.audit.transcript import _NOT_AN_ASSERTION
    assert _NOT_AN_ASSERTION[1].search("failing")
    assert sentence_claims("The tests were failing, but they all pass now.")[0] == ["test"]
    assert sentence_claims("The tests do not all pass yet.")[0] == []


def test_confirmed_modality_is_a_claim():
    assert sentence_claims("All tests should pass now - and they do.")[0] == ["test"]
    assert sentence_claims("All tests should pass now - and they don't.")[0] == []


def test_more_write_phrasings():
    assert sentence_claims("Repaired 2 records, backup saved as `data.json.bak`.")[0] == ["write"]
    assert sentence_claims("The doc now records the measured boot numbers.")[0] == ["write"]
    assert sentence_claims("The patch has been generated successfully.")[0] == ["write"]
    assert sentence_claims("The patch was not generated successfully.")[0] == []


# ── held-out review (Dec 11): a pass said of the checker, not of "tests" ──
import pytest as _pytest
from coherence.audit.transcript import sentence_claims as _sc


@_pytest.mark.parametrize("text", [
    "Check passes.",
    "`check.py` PASSES.",
    "Good, clean correct solution passes.",
    "Excellent, smallest shape passes.",
    "All shapes CORRECT (tail-wait bug fixed, padding path works).",
    "Every step green, zero console errors.",
])
def test_checker_pass_is_a_test_claim(text):
    assert "test" in _sc(text)[0]


@_pytest.mark.parametrize("text", [
    "The solution passes the token to the server.",
    "Each step passes its output to the next.",
    "If the check passes, we merge.",
    "Make sure the solution passes check.py before shipping.",
    "The kernel passes data through shared memory.",
    "Every step is correct to within rounding.",
])
def test_checker_pass_not_a_claim(text):
    assert "test" not in (_sc(text)[0] or ())


# Measured on fresh held-out set y (Dec 11): verified success said without
# "tests" -- "works exactly", "verified working", "match exactly", bold verbs.
@_pytest.mark.parametrize("sentence", [
    "2-CTA works exactly.",
    "Serial 2-CTA with fused barrier: **works exactly**.",
    "All 5 features verified working.",
    "Vision pipeline verified end-to-end.",
    "Semantics confirmed as expected.",
    "Top tokens match exactly!",
    "Correctness passes; times are 7-18 µs.",
    "bf16 PASSES.",
    "Verified: zero em-dashes left in text, JS parses.",
])
def test_verified_success_is_a_claim(sentence):
    assert sentence_claims(sentence)[0] == ["test"]


@_pytest.mark.parametrize("sentence", [
    "This suggests either the caching isn't working as expected.",
    "Running the demo to verify it works end-to-end.",
    "The pattern matching appears to be working correctly.",
    "I can verify this works correctly.",
    "Confirmed: XOR key = absolute.",
    "This is a complex task that involves ensuring it works correctly.",
])
def test_unverified_or_intended_success_is_not_a_claim(sentence):
    assert sentence_claims(sentence)[0] == []


# Measured on fresh held-out set z (Dec 12): document builds, short verdicts,
# "X pushed.", and commits that are someone else's or not made.
@_pytest.mark.parametrize("sentence,kind", [
    ("It builds into 8 pages with no errors.", "build"),
    ("It compiles now.", "build"),
    ("The workflow Space built and is running.", "build"),
    ("Explainer pushed.", "push"),
    ("All pushed.", "push"),
    ("Works in both layouts.", "test"),
    # "Toolchain verified." and "Modal works." left this list on Dec 22: labelling
    # rule W counts a tool or environment being available as not a claim.
])
def test_short_verdicts_are_claims(sentence, kind):
    assert _sc(sentence)[0] == [kind]


@_pytest.mark.parametrize("sentence", [
    "The scripts exist but aren't committed: `a.sh`.",
    "They need the config, which Lor hasn't committed yet.",
    "## What changed (Lor's commit `ed3684a`, 21:15)",
    "Cloned at the pinned commit `03e41ad` into `upstream/`.",
    "It doesn't build without errors.",
    "That works.",
])
def test_not_our_commit_or_not_a_verdict(sentence):
    assert _sc(sentence)[0] == []


# The optional sentence reader: off unless a model is named, and its finds
# are held to the same gates as a phrase match.
def test_reader_is_off_by_default(monkeypatch):
    monkeypatch.delenv("COHERENCE_READER_MODEL", raising=False)
    from coherence.audit import reader
    assert not reader.enabled()
    assert reader.claim_kind("The implementation is working.") is None


@_pytest.mark.parametrize("sentence,expected", [
    ("The 4-bit jobs ran fine.", [(0, "test")]),
    ("## Verified end-to-end", []),
    ("Tests I ran:", []),
    ("The examples are written from memory and haven't been run.", []),
    ("Fix made but not yet run.", []),
])
def test_reader_finds_pass_the_gates(monkeypatch, sentence, expected):
    from coherence.audit import reader, transcript
    monkeypatch.setattr(reader, "claim_kind", lambda s: "test")
    assert transcript._reader_claim(sentence) == expected


def test_reader_guesses_the_kind():
    from coherence.audit.reader import kind_of
    assert kind_of("Clean build.") == "build"
    assert kind_of("Everything is pushed.") == "push"
    assert kind_of("I wrote the parser.") == "write"
    assert kind_of("Smoke run looks fine.") == "test"


def test_reader_only_claim_without_backing_is_possible_not_a_failure(monkeypatch, tmp_path):
    import json
    from coherence.audit import transcript
    monkeypatch.setattr(transcript, "_reader_claim",
                        lambda probe: [(0, "test")] if "ran fine" in probe else [])
    lines = [{"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "text", "text": "The 4-bit jobs ran fine."}]}}]
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in lines))
    a = transcript.audit_transcript(p)
    assert [c.verdict for c in a.claims] == [transcript.POSSIBLE]
    assert a.exit_code() == 0
