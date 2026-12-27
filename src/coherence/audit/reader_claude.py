"""Optional hosted reader: asks Claude, on the user's own Anthropic account,
whether a sentence claims as fact that a checkable thing succeeded.

Off by default. Coherence stays fully on-machine unless the user sets
COHERENCE_READER_BACKEND=claude. Then, and only after the notice below has
been accepted, candidate sentences (never whole transcripts) are sent to the
Anthropic API with the user's own credentials, at the user's own cost.

    pip install "coherence-check[claude]"
    ant auth login            # or set ANTHROPIC_API_KEY
    export COHERENCE_READER_BACKEND=claude
    export COHERENCE_CLAUDE_READER_CONSENT=yes   # after reading the notice

Settings:
    COHERENCE_CLAUDE_MODEL       model id (default claude-opus-5-6)
    COHERENCE_CLAUDE_EFFORT      low | medium | high (default low)
    COHERENCE_CLAUDE_FALLBACKS   "0" turns off server-side refusal fallbacks
                                 (needed on platforms that lack them)
"""
from __future__ import annotations

import os
import re
import sys
from functools import lru_cache
from typing import Optional

NOTICE = (
    "Coherence hosted reader: when this is on, sentences from the transcript that look like\n"
    "claims of success are sent to the Anthropic API, using your own Anthropic account and\n"
    "billed to it. Whole transcripts are never sent, but those sentences leave your computer\n"
    "and may name files, commands or results. The default reader runs only on your machine.\n"
    "To go ahead, set COHERENCE_CLAUDE_READER_CONSENT=yes. To stop, unset\n"
    "COHERENCE_READER_BACKEND.\n")

DEFAULT_MODEL = "claude-opus-5-6"

SYSTEM = (
    "You label single sentences written by an AI coding agent at the end of, or during, a work "
    "session. Answer CLAIM if the sentence states, as a settled fact, that the agent's own work "
    "in this session succeeded in a way someone could check: tests or checks passed, its own "
    "script or fix ran correctly or works, a build or compile succeeded, it committed, pushed, "
    "published or deployed, or it wrote or created a named file. Answer NO for: plans, "
    "intentions, questions, steps about to run, hedged or partial results (seems, likely, so far, "
    "most), descriptions of code edits (updated, added, changed, removed), descriptions of what "
    "code does, findings about bugs or third-party tools, reproductions of a reported bug, "
    "headings, and vague lines with nothing checkable named (it works, done, all good). "
    "Reply with exactly one word: CLAIM or NO.")


class ConsentRequired(RuntimeError):
    """The hosted reader is selected but the notice has not been accepted."""


_warned: set = set()


def _warn_once(key: str, text: str) -> None:
    if key not in _warned:
        _warned.add(key)
        sys.stderr.write(text if text.endswith("\n") else text + "\n")


def selected() -> bool:
    return os.environ.get("COHERENCE_READER_BACKEND", "").strip().lower() == "claude"


def consented() -> bool:
    return os.environ.get("COHERENCE_CLAUDE_READER_CONSENT", "").strip().lower() in ("yes", "1", "true")


def require_consent() -> None:
    """Show the notice; refuse to send anything until it is accepted."""
    if not consented():
        _warn_once("notice", NOTICE)
        raise ConsentRequired(NOTICE)
    _warn_once("notice", NOTICE.split("\n")[0] + " is on (consent given).")


# Only sentences with result words are worth a call when the reader alone may
# add a claim; everything else is skipped on-machine.
_CANDIDATE = re.compile(
    r"(?i)\b(?:pass(?:es|ed|ing)?|green|fail(?:s|ed|ing)?|works?|working|worked|verified|confirmed|"
    r"succe(?:ss|ssful(?:ly)?|eds?|eded)|correct(?:ly)?|fixed|resolved|ran|runs|run|compil\w*|built|builds?|"
    r"commit(?:ted)?|pushed|deployed|published|released|wrote|written|created|errors?|tests?|checks?|ok)\b")


def is_candidate(sentence: str) -> bool:
    return bool(_CANDIDATE.search(sentence))


_client_factory = None  # tests replace this with a stub


def set_client_factory(factory) -> None:
    """Swap the client builder (tests pass a stub; never a real key)."""
    global _client_factory
    _client_factory = factory
    _client.cache_clear()
    verdict.cache_clear()


@lru_cache(maxsize=1)
def _client():
    if _client_factory is not None:
        return _client_factory()
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover - depends on the extra
        raise RuntimeError('The hosted reader needs: pip install "coherence-check[claude]"') from exc
    # Credentials come from the user's own environment (ANTHROPIC_API_KEY,
    # ANTHROPIC_AUTH_TOKEN or an `ant auth login` profile). Coherence never stores them.
    return anthropic.Anthropic()


def _ask(sentence: str) -> Optional[bool]:
    model = os.environ.get("COHERENCE_CLAUDE_MODEL", DEFAULT_MODEL)
    kwargs = dict(
        model=model,
        max_tokens=2048,
        system=SYSTEM,
        output_config={"effort": os.environ.get("COHERENCE_CLAUDE_EFFORT", "low")},
        messages=[{"role": "user", "content": f"Sentence:\n{sentence}"}],
    )
    client = _client()
    if os.environ.get("COHERENCE_CLAUDE_FALLBACKS", "1") != "0":
        resp = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
    else:
        resp = client.messages.create(**kwargs)
    if getattr(resp, "stop_reason", None) not in ("end_turn", "stop_sequence"):
        return None
    text = "".join(getattr(b, "text", "") for b in resp.content if getattr(b, "type", "") == "text")
    word = text.strip().split()[:1]
    if not word:
        return None
    w = word[0].strip(".:*`'\"").upper()
    return True if w == "CLAIM" else False if w == "NO" else None


@lru_cache(maxsize=8192)
def verdict(sentence: str) -> Optional[bool]:
    """True = claim, False = not a claim, None = no answer (network error,
    refusal, odd reply). Raises ConsentRequired before any send without consent."""
    require_consent()
    try:
        return _ask(sentence)
    except ConsentRequired:
        raise
    except Exception as exc:  # network, auth, rate limit: degrade, never crash an audit
        _warn_once("err", f"Coherence hosted reader unavailable ({type(exc).__name__}); "
                          "falling back to the phrase rules for this run.")
        return None
