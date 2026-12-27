"""Optional sentence reader: a small local model that scores whether a
sentence claims, as fact, that a checkable thing succeeded.

Phrase lists catch the wordings they were written for and miss new ones
("ran fine", "Clean build.", "every check is zero"). The reader catches
claims by meaning. It runs on the user's own machine (no API calls, about
5 ms a sentence on CPU) and is off unless COHERENCE_READER_MODEL names a
model directory. Its finds still pass Coherence's own title, negation and
hedge gates, and the phrase list stays the first word on every sentence.

Needs the optional extra: pip install "coherence-check[reader]".
"""
from __future__ import annotations

import os
import re
from functools import lru_cache
from typing import Optional

THRESHOLD = float(os.environ.get("COHERENCE_READER_THRESHOLD", "0.9"))
# In agree mode (COHERENCE_READER_MODE=agree) a phrase match must also score
# at least this much: a second opinion, so it can sit lower than THRESHOLD.
AGREE_THRESHOLD = float(os.environ.get("COHERENCE_READER_AGREE_THRESHOLD", "0.5"))

_KIND_HINTS = [
    ("build", re.compile(r"\b(build|builds|built|compile[sd]?|compiling)\b", re.I)),
    ("push", re.compile(r"\bpush(ed|es)?\b", re.I)),
    ("commit", re.compile(r"\bcommit(ted|s)?\b", re.I)),
    ("deploy", re.compile(r"\b(deploy(ed|s)?|live at|is live)\b", re.I)),
    ("publish", re.compile(r"\b(publish(ed)?|released|uploaded)\b", re.I)),
    ("write", re.compile(r"^\W*(I\s+)?(wrote|added|created|fixed)\b", re.I)),
]


def _hosted() -> bool:
    from coherence.audit import reader_claude
    return reader_claude.selected()


def enabled() -> bool:
    """A reader is on: a local model directory, or the opt-in hosted reader."""
    return bool(os.environ.get("COHERENCE_READER_MODEL")) or _hosted()


@lru_cache(maxsize=1)
def _load():
    path = os.environ["COHERENCE_READER_MODEL"]
    try:
        import torch  # noqa: F401
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
    except ImportError as exc:  # pragma: no cover - depends on the extra
        raise RuntimeError(
            'The sentence reader needs: pip install "coherence-check[reader]"') from exc
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForSequenceClassification.from_pretrained(path).eval()
    return tok, model


def score(sentence: str) -> float:
    """Probability that the sentence is a claim of success."""
    if _hosted():
        # The hosted reader answers yes or no. With no answer, return the agree
        # cut-off: a phrase match keeps its claim (rules-only behaviour) and the
        # reader adds nothing on its own.
        from coherence.audit import reader_claude
        v = reader_claude.verdict(sentence, reader_claude.current_context())
        return AGREE_THRESHOLD if v is None else (1.0 if v else 0.0)
    return _local_score(sentence)


@lru_cache(maxsize=4096)
def _local_score(sentence: str) -> float:
    import torch

    tok, model = _load()
    with torch.no_grad():
        enc = tok([sentence], truncation=True, max_length=96, return_tensors="pt")
        return float(torch.softmax(model(**enc).logits, -1)[0, 1])


def kind_of(sentence: str) -> str:
    for kind, rx in _KIND_HINTS:
        if rx.search(sentence):
            return kind
    return "test"


def claim_kind(sentence: str) -> Optional[str]:
    """The kind of claim the reader finds, or None (also when it is off)."""
    if not enabled():
        return None
    if _hosted():
        from coherence.audit import reader_claude
        if not reader_claude.is_candidate(sentence):
            return None  # no result words: not worth a call
    if score(sentence) < THRESHOLD:
        return None
    return kind_of(sentence)
