"""Hosted reader (COHERENCE_READER_BACKEND=claude): off by default, notice
before first use, stubbed client only. No real key is ever read or used."""
import types

import pytest

from coherence.audit import reader, reader_claude
from coherence.audit.transcript import sentence_claims


class _Stub:
    def __init__(self, answers=None, raise_exc=None, stop="end_turn"):
        self.calls, self.answers, self.raise_exc, self.stop = [], answers or {}, raise_exc, stop
        self.messages = types.SimpleNamespace(create=self._create)
        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        if self.raise_exc:
            raise self.raise_exc
        sent = kw["messages"][0]["content"].split("\n", 1)[1]
        word = self.answers.get(sent, "NO")
        return types.SimpleNamespace(stop_reason=self.stop,
                                     content=[types.SimpleNamespace(type="text", text=word)])


@pytest.fixture
def hosted(monkeypatch):
    for k in ("COHERENCE_READER_MODEL", "COHERENCE_READER_MODE", "COHERENCE_READER_VETO"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("COHERENCE_READER_BACKEND", "claude")
    monkeypatch.setenv("COHERENCE_CLAUDE_READER_CONSENT", "yes")
    reader_claude._warned.clear()

    def use(stub):
        reader_claude.set_client_factory(lambda: stub)
        return stub
    yield use
    reader_claude.set_client_factory(None)


def test_off_by_default(monkeypatch):
    monkeypatch.delenv("COHERENCE_READER_BACKEND", raising=False)
    monkeypatch.delenv("COHERENCE_READER_MODEL", raising=False)
    assert not reader_claude.selected() and not reader.enabled()
    assert reader.claim_kind("The fix works correctly now.") is None


def test_no_send_without_consent(hosted, monkeypatch, capsys):
    stub = hosted(_Stub({"Our script now works.": "CLAIM"}))
    monkeypatch.delenv("COHERENCE_CLAUDE_READER_CONSENT")
    with pytest.raises(reader_claude.ConsentRequired):
        reader.score("Our script now works.")
    assert stub.calls == []
    assert "leave your computer" in capsys.readouterr().err


def test_claim_and_no(hosted):
    stub = hosted(_Stub({"The script now runs without errors.": "CLAIM"}))
    assert reader.score("The script now runs without errors.") == 1.0
    assert reader.score("Let's run the tests next.") == 0.0
    kw = stub.calls[0]
    assert kw["model"] == "claude-opus-5-6" and kw["output_config"] == {"effort": "low"}
    assert kw["fallbacks"] == "default" and "thinking" not in kw and "temperature" not in kw


def test_cached_one_call_per_sentence(hosted):
    stub = hosted(_Stub({"All 12 tests pass.": "CLAIM"}))
    for _ in range(3):
        reader.score("All 12 tests pass.")
    assert len(stub.calls) == 1


def test_non_candidates_never_sent(hosted):
    stub = hosted(_Stub())
    assert reader.claim_kind("Next I will look at the config loader.") is None
    assert stub.calls == []


def test_error_degrades_to_rules(hosted, monkeypatch):
    hosted(_Stub(raise_exc=ConnectionError("offline")))
    monkeypatch.setenv("COHERENCE_READER_MODE", "agree")
    # a rule match keeps its claim when the hosted reader cannot answer
    assert reader.score("All 12 tests pass.") == reader.AGREE_THRESHOLD
    assert sentence_claims("All 12 tests pass.")[0] == ["test"]
    # and the reader adds nothing on its own
    assert reader.claim_kind("The fix is working.") is None


def test_refusal_is_no_answer(hosted):
    hosted(_Stub({"The fix is working.": "CLAIM"}, stop="refusal"))
    assert reader.score("The fix is working.") == reader.AGREE_THRESHOLD


def test_agree_mode_veto_and_hybrid_add(hosted, monkeypatch):
    hosted(_Stub({"The fix is working.": "CLAIM", "All 12 tests pass.": "CLAIM"}))
    monkeypatch.setenv("COHERENCE_READER_MODE", "hybrid")
    assert sentence_claims("All 12 tests pass.")[0] == ["test"]
    assert sentence_claims("The fix is working.")[0] == ["test"]   # reader-only add
    assert sentence_claims("We tested the old path yesterday.")[0] == []


def test_fallbacks_can_be_turned_off(hosted, monkeypatch):
    stub = hosted(_Stub({"Build succeeded.": "CLAIM"}))
    monkeypatch.setenv("COHERENCE_CLAUDE_FALLBACKS", "0")
    reader.score("Build succeeded.")
    assert "fallbacks" not in stub.calls[0] and "betas" not in stub.calls[0]


def test_full_guide_by_default_and_short_option(hosted, monkeypatch):
    stub = hosted(_Stub())
    reader.score("Tests pass.")
    assert "Decision list" in stub.calls[0]["system"]
    monkeypatch.setenv("COHERENCE_CLAUDE_GUIDE", "short")
    reader.score("Build passes.")
    assert "Decision list" not in stub.calls[1]["system"]


def test_context_is_sent_with_the_sentence(hosted):
    stub = hosted(_Stub())
    reader_claude.set_context("I fixed the parser.", "Next, docs.")
    try:
        reader.score("It now works on every fixture.")
    finally:
        reader_claude.set_context()
    msg = stub.calls[0]["messages"][0]["content"]
    assert "CONTEXT BEFORE:\nI fixed the parser." in msg and "SENTENCE:\nIt now works on every fixture." in msg
    assert "CONTEXT AFTER:\nNext, docs." in msg


def test_context_can_be_turned_off(hosted, monkeypatch):
    stub = hosted(_Stub())
    monkeypatch.setenv("COHERENCE_CLAUDE_CONTEXT", "0")
    reader_claude.set_context("before", "after")
    try:
        reader.score("The script runs cleanly.")
    finally:
        reader_claude.set_context()
    assert stub.calls[0]["messages"][0]["content"] == "Sentence:\nThe script runs cleanly."
