"""Select and split the v3 PUBLIC corpus from openly licensed session datasets.

Why v3 is public: v1 and v2 are private sessions, so nobody else can re-run
them, and both have now been read for errors. v3 is built from public Claude
Code-format session logs on the Hugging Face Hub, so anyone can rebuild the
exact corpus from `evals/v3/manifest.json` (dataset, file, SHA-256) and check
the numbers. The transcripts themselves are not redistributed here.

Selection is by SHAPE and a seeded shuffle -- never by what the auditor does
on a session. Eligible: >= 3 Bash calls and >= 8 assistant texts (the v2 rule).
Split by session, alternating within each source after the shuffle:
  dev  -- read freely, tune against
  test -- labels and sentences are not read by whoever changes the auditor;
          scored once per release

Usage: python3 evals/build_corpus_v3.py <downloads_dir>
  <downloads_dir>/<owner>__<dataset>/<file>.jsonl, as fetch_corpus_v3.py lays it out
"""
from __future__ import annotations
import hashlib, json, pathlib, random, shutil, subprocess, sys

OUT = pathlib.Path("evals/v3/transcripts")
SEED = 20261209
# (dataset, licence, how many eligible sessions to take; None = all)
SOURCES = [
    ("armand0e/claude-fable-5-claude-code", "mit", None),
    ("AlinCiocan/fable-5-claude-code-traces", "cc-by-4.0", None),
    ("crispwisp/wisp-claude-code-sessions", "mit", None),
    ("victor/fable-5-boeing-747-trace", "mit", None),
    ("Neurips-2026-MLIntern-Repro/neurips26-repro-agent-traces-claude-code", "cc-by-4.0", None),
    ("Infatoshi/kernelbench-hard-traces", "mit", 10),
    ("CooperBench/qwen9b-solo-claude-code", "mit", 6),
    ("choucsan/mimo-claude-code-traces-1k", "mit", None),
]


def shape(raw: str):
    bash = texts = 0
    for line in raw.splitlines():
        try:
            d = json.loads(line)
        except Exception:
            continue
        msg = d.get("message") if isinstance(d, dict) else None
        for c in (msg or {}).get("content") or [] if isinstance(msg, dict) else []:
            if isinstance(c, dict):
                if c.get("type") == "tool_use" and c.get("name") == "Bash":
                    bash += 1
                elif c.get("type") == "text" and d.get("type") == "assistant":
                    texts += 1
    return bash, texts


def main(downloads: str):
    if subprocess.run(["git", "check-ignore", "-q", str(OUT / "dev" / "d00.jsonl")]).returncode:
        sys.exit("refusing: evals/v3/transcripts/ is not gitignored")
    rng = random.Random(SEED)
    seen, files, counter = set(), [], {"dev": 0, "test": 0}
    for ds, licence, take in SOURCES:
        src = pathlib.Path(downloads) / ds.replace("/", "__")
        elig = []
        for p in sorted(src.glob("*.jsonl")):
            raw = p.read_text(encoding="utf-8", errors="replace")
            h = hashlib.sha256(raw.encode()).hexdigest()
            bash, texts = shape(raw)
            if h in seen or bash < 3 or texts < 8:
                continue
            seen.add(h)
            elig.append((p, h, bash, texts))
        rng.shuffle(elig)
        n_elig = len(elig)
        if take is not None:
            elig = elig[:take]
        for i, (p, h, bash, texts) in enumerate(elig):
            split = "dev" if i % 2 == 0 else "test"
            fid = f"{split[0]}{counter[split]:02d}"
            counter[split] += 1
            (OUT / split).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, OUT / split / f"{fid}.jsonl")
            files.append(dict(id=fid, split=split, dataset=ds, licence=licence,
                              file=p.name.replace("__", "/"), sha256=h,
                              bytes=p.stat().st_size, bash_calls=bash, assistant_texts=texts,
                              eligible_in_source=n_elig))
    json.dump(dict(created="2026-12-09", corpus="v3-public", seed=SEED, n=len(files),
                   selection="eligible by shape (>=3 Bash calls, >=8 assistant texts), seeded "
                             "shuffle per source, alternating dev/test; not stratified on auditor output",
                   note="Public datasets on the Hugging Face Hub; transcripts are not redistributed "
                        "here. `file` is the path inside the dataset repo.",
                   files=files), open("evals/v3/manifest.json", "w"), indent=1)
    print(json.dumps({"sessions": len(files), **counter}))


if __name__ == "__main__":
    main(sys.argv[1])
