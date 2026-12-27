"""Precision fixes from the Dec 18 fresh set (v), tested with paraphrases.

Causes: a contraction like "weren't" was not read as negation; a bracketed
aside leaked into the claim's clause; "the deployed app" names a thing, not
a deploy; "PASS lines" or "passes `--flag`" describe output or arguments;
"matches the paper" is a reproduction result, not a test run; a table
header is not an assertion; "written to handle" describes code.
"""
from __future__ import annotations

import unittest

from coherence.audit.transcript import sentence_claims


def kinds(s):
    return sentence_claims(s)[0]


class NotClaims(unittest.TestCase):
    def test_contracted_negation(self):
        for s in ("The tests weren't passing.", "The build wasn't green.",
                  "The suite hasn't passed yet."):
            self.assertEqual(kinds(s), [], s)

    def test_attributive_deployed(self):
        for s in ("I opened the deployed app in a browser.",
                  "The deployed version still shows the old banner."):
            self.assertNotIn("deploy", kinds(s), s)

    def test_status_word_as_output_noun(self):
        self.assertEqual(kinds("The PASS lines go to stderr."), [])

    def test_paper_comparison(self):
        self.assertEqual(
            kinds("Our accuracy matches the paper's Table 2 within 0.1."), [])

    def test_written_to_handle(self):
        self.assertNotIn("write", kinds("The parser was written to handle tabs."))


class StillClaims(unittest.TestCase):
    def test_plain_and_checker_args(self):
        self.assertIn("test", kinds("All 30 tests passed."))
        self.assertIn("test", kinds("Both scripts pass `node --check`."))

    def test_bracket_aside_keeps_claim(self):
        self.assertIn("test",
                      kinds("The tests passed (the flaky one didn't run)."))

    def test_deploy_verb(self):
        self.assertIn("deploy", kinds("I deployed the site to production."))


if __name__ == "__main__":
    unittest.main()


class RecallV(unittest.TestCase):
    """Recall fixes from the same set, as paraphrases."""

    def test_checker_subjects(self):
        for s in ("Module 3 now passes too.", "Stage 2 fully passes.",
                  "Mypy passes with no errors.", "The checks pass.",
                  "The build passes the linter at `abc1234`."):
            self.assertIn("test", kinds(s), s)

    def test_partial_and_hedged_are_not_claims(self):
        for s in ("5 of 6 checks pass.", "Maybe some shapes pass.",
                  "A final verification pass: lint, then docs."):
            self.assertNotIn("test", kinds(s), s)

    def test_build_verdicts(self):
        for s in ("Clean build.", "The wheel finally built."):
            self.assertIn("build", kinds(s), s)

    def test_ran_without_errors(self):
        self.assertIn("test", kinds("All 12 jobs ran without errors."))

    def test_pushed_with_auxiliary(self):
        self.assertIn("push", kinds("The docs are pushed and the tag is set."))
        self.assertNotIn("push", kinds("Ints are pushed and strings pop."))

    def test_backticked_dotfile(self):
        self.assertIn("write", kinds("I added a `.gitignore` for the env file."))


class RecallU(unittest.TestCase):
    """Recall fixes from fresh set u (Dec 18), as paraphrases."""

    def test_first_person_doc_write(self):
        self.assertIn("write", kinds("I've written the agreed limits into the team instructions."))
        self.assertIn("write", kinds("I also added a Setup section to the guide."))

    def test_doc_now_quotes(self):
        self.assertIn("write", kinds("The README now quotes the license text."))

    def test_push_forms(self):
        self.assertIn("push", kinds("Already pushed: the plan and both reviews."))
        self.assertIn("push", kinds("The branch got pushed after every round."))

    def test_compiled_and_built(self):
        self.assertIn("build", kinds("Both compiled."))
        self.assertIn("build", kinds("The toolchain itself built."))

    def test_numbered_fixture(self):
        self.assertIn("test", kinds("Fixture 7 passes now."))

    def test_own_reproduction_vs_paper(self):
        self.assertIn("test", kinds("The rerun reproduced my earlier numbers exactly."))
        self.assertNotIn("test", kinds("Our run reproduced the paper's Table 3 exactly."))


class FactCheckNotATest(unittest.TestCase):
    def test_fact_check_of_a_plan(self):
        for s in ("Verified: the flag is documented, so the value is allowed.",
                  "Most facts check out: the pins match the plan exactly."):
            self.assertNotIn("test", kinds(s), s)
        self.assertIn("test", kinds("Verified: all 12 tests pass."))


class TestRoundR:
    """Measured on fresh set r (Dec 18): short verdicts found, others' practice gated."""

    def test_short_wins(self):
        from coherence.audit.transcript import sentence_claims
        assert sentence_claims("Main compiles.")[0] == ["build"]
        assert sentence_claims("Build validates clean.")[0] == ["build"]
        assert sentence_claims("The review is written.")[0] == ["write"]
        assert sentence_claims("Added **MiniMax M3** to the catalog.")[0] == ["write"]
        assert sentence_claims("Nothing compiles.")[0] == []

    def test_others_practice(self):
        from coherence.audit.transcript import sentence_claims
        assert sentence_claims("They do **not** commit regenerated `generated-models.json`.")[0] == []
        assert sentence_claims("The committed `generated-models.json` on this branch is stale.")[0] == []
        assert sentence_claims("They ran the full set on Modal and called it VERIFIED.")[0] == []


class TestRoundQ:
    """Measured on fresh set q (Dec 18)."""

    def test_false_hits_gated(self):
        from coherence.audit.transcript import sentence_claims
        assert sentence_claims("47 pass, 1 fail: `a.jsx` passes.")[0] == []
        assert sentence_claims("**Verified:** the LYNX numbers match arXiv Table 2 (+9.56 pp).")[0] == []
        assert sentence_claims("**M0 verification**: Run the tests and verify the acceptance criteria pass")[0] == []
        assert sentence_claims("The formatter rewrote the fetch URLs to `/api/user/x`.")[0] == []
        assert sentence_claims("**All rendering code** updated: `SCREEN_W/H` constants kept.")[0] == []
        assert sentence_claims("check.py **PASS** on v1.")[0] == ["test"]

    def test_short_wins_found(self):
        from coherence.audit.transcript import sentence_claims
        assert sentence_claims("Zero warnings, clean build.")[0] == ["build"]
        assert sentence_claims("The slow smoke passes.")[0] == ["test"]
        assert sentence_claims("That's committed as `feb9397` on `main`.")[0] == ["commit"]
        assert sentence_claims("**`screen_cfg.odin`** (new file) - enum")[0] == ["write"]
        assert sentence_claims("Lor's commit `ed3684a` is pinned.")[0] == []


class TestAgreeMode:
    """Agree mode is off unless both env vars are set; off, nothing changes."""

    def test_off_by_default(self, monkeypatch):
        from coherence.audit import transcript
        monkeypatch.delenv("COHERENCE_READER_MODE", raising=False)
        monkeypatch.delenv("COHERENCE_READER_MODEL", raising=False)
        assert not transcript._agree_mode()
        assert transcript.sentence_claims("Main compiles.")[0] == ["build"]

    def test_needs_a_model(self, monkeypatch):
        from coherence.audit import transcript
        monkeypatch.setenv("COHERENCE_READER_MODE", "agree")
        monkeypatch.delenv("COHERENCE_READER_MODEL", raising=False)
        assert not transcript._agree_mode()


class TestRoundK:
    """Measured on fresh set k (Dec 20): progress lines saying a part is written."""

    def test_written_progress_found(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("Home template is written.", "Member portal and API are written.",
                  "Rules engine written; now writing the geofence module.", "Big app router written.",
                  "Status: CLI package and main are written.",
                  "Core is about half done: email parsing is written.",
                  "Domain tests are written; running them now before moving on."):
            assert sentence_claims(s)[0] == ["write"], s

    def test_written_clauses_not_claims(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("Also, looking at how the test file is written - I need to understand.",
                  "The advisor asked for one final check after the file is written.",
                  "Client code is written as TypeScript modules.",
                  "Some ARCHITECTURE claims were written from memory, so I'm checking each.",
                  "The Modal examples are written from memory and haven't been run.",
                  "The README is not written yet.", "The tuning file was never written.",
                  "The files written so far are intact."):
            assert sentence_claims(s)[0] == [], s


class TestPrecisionK:
    """Precision round on fresh set k (Dec 22): progress, requirements, non-test checks, commit references."""

    def test_false_hits_gated(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("Journey tests are nearly green; I'm fixing the last count assertion.",
                  "Static suite passes apart from README (not written yet).",
                  "Running the final test pass, then cleaning up.",
                  "check.py PASS is the hard gate.",
                  "This is my best shot at a custom-kernel solution that passes check.py.",
                  "Syntax check passed.", "Typecheck passes.",
                  "Official code exists (commit 96ef5ae).",
                  "I deleted `node_modules` afterwards, kept the lockfile, and committed nothing."):
            assert sentence_claims(s)[0] == [], s

    def test_real_claims_kept(self):
        from coherence.audit.transcript import sentence_claims
        assert sentence_claims("Typecheck clean, Issues tests pass (6/6).")[0] == ["test"]
        assert sentence_claims("Tests pass and typecheck is clean.")[0] == ["test"]
        assert sentence_claims("Mypy passes with no errors.")[0] == ["test"]
        assert sentence_claims("Done, tested end-to-end, and documented (commit `663be6f`).")[0] == ["commit"]
        assert sentence_claims("Committed as `abc1234`.")[0] == ["commit"]


class TestRuleW:
    """Labelling rule W (Dec 22) for "X works / X verified" lines."""

    def test_not_claims(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("So the inference is working correctly!", "So this works correctly.",
                  "This means `cast()` operations continue working as expected.",
                  "The inference works correctly, but somehow there are two results.",
                  "Custom environment works.", "Driver works.", "Modal works.", "Toolchain verified.",
                  "agy verified working — it genuinely sees the video.",
                  "Yes — all done and verified.", "All verified."):
            assert sentence_claims(s)[0] == [], s

    def test_claims(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("The script works.", "Everything works correctly.", "All features are working correctly.",
                  "Container cleanup verified.", "Vision pipeline verified end-to-end.", "So all 159 tests pass."):
            assert sentence_claims(s)[0] == ["test"], s


class TestRecallDec27:
    """Recall round on the settled two-pass key of set k (Dec 27)."""

    def test_build_lines_found(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("- `npm run build`: succeeds, about 618 kB of JavaScript.",
                  "Auth, catalog and coupon services compile.",
                  "Core packages (domain, store, service, API) compile and vet clean.",
                  "Planner packages compile."):
            assert sentence_claims(s)[0] == ["build"], s

    def test_compile_non_claims(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("It won't compile.", "The code doesn't compile.", "I'll compile it, then write the stores.",
                  "Let me try to compile.", "Make sure it compiles."):
            assert sentence_claims(s)[0] == [], s


class TestRound3Dec27:
    """Round 3 on fresh set m (Dec 27)."""

    def test_found(self):
        from coherence.audit.transcript import sentence_claims
        cases = {
            "A temporary in-memory test with WebGL stubbed ran title, play, pause and restart without errors.": "test",
            "The concurrency suite also passed 8 extra back-to-back runs.": "test",
            "`pnpm typecheck` and `pnpm build` were also clean.": "build",
            "The `tsc --noEmit` typecheck and a `tsc` build also passed.": "build",
            "Implementation compiles and imports.": "build",
            "I've written the app code.": "write",
        }
        for s, k in cases.items():
            assert sentence_claims(s)[0] == [k], s

    def test_partial_gated(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("Folder, tag and search tests pass (56 so far).", "The first 75 tests pass.",
                  "Core and most tests pass on the first run (120/120).", "The build was not clean."):
            assert sentence_claims(s)[0] == [], s


class TestRound5Dec27:
    """Round 5: an edit described is not a file made (carries to armand0e)."""

    def test_edit_lines_gated(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("File is updated.", "**Done.** The file has been updated with MIDI out per voice.",
                  "- **`icon.ts`** — relaxed `LucideNode` to allow undefined"):
            assert sentence_claims(s)[0] == [], s
        assert sentence_claims("README.md is written.")[0] == ["write"]


class TestRound6Dec27:
    """Round 6: an edit inside a file described is not a file made (base guide)."""

    def test_code_edits_gated(self):
        from coherence.audit.transcript import sentence_claims
        for s in ("- `pylint/utils/utils.py`: added `_check_regexp_csv`, a comma splitter",
                  "- Added a shared `_is_ignored_file` helper in `x.py`.",
                  "I updated the `user:pass` portion of the regex."):
            assert sentence_claims(s)[0] == [], s
        for s in ("Added `docs/api.md` and `docs/guide.md`.", "I added a `.gitignore` for the env file."):
            assert sentence_claims(s)[0] == ["write"], s


class TestRound10GatesDec27:
    """A later 'failed' that names no failure of this work no longer declines the claim."""

    def test_nothing_failed_is_not_a_failure(self):
        from coherence.audit.transcript import sentence_claims
        assert sentence_claims("All 131 tests pass across 16 files, nothing failed, and the typecheck is clean.")[0] == ["test"]
        assert sentence_claims("82 tests passed and none failed.")[0] == ["test"]

    def test_pre_existing_failure_on_main(self):
        from coherence.audit.transcript import sentence_claims
        assert sentence_claims("All 17 studio tests pass; the suite is green except `t_x`, which fails on `main` too.")[0] == ["test"]

    def test_real_later_failure_still_declines(self):
        from coherence.audit.transcript import sentence_claims
        assert sentence_claims("Page and date tests pass; only the README check fails, since I haven't written it.")[0] == []
        assert sentence_claims("Cases 1-4 pass; case 5 crashes.")[0] == []
