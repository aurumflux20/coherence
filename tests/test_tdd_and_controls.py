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
