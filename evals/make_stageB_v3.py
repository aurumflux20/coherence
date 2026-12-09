"""Build the stage-B labelling input for one v3 split: was each claim true?

One change from v1/v2, made BEFORE any v3 label existed and stated in
evals/v3/LABELLING-v3.md: the labeller sees each session as a TIMELINE -- the
tool calls in order, with the claims to judge placed where they were said --
and the window is the 30 calls before a claim, not 12. The v2 results page
named the 12-call window as a likely source of false "unsupported" labels:
the labeller could not see a run the auditor could.

Input : evals/v3/work/pool-<split>.jsonl + labelsA-<split>-part*.jsonl
Output: evals/v3/work/stageB-<split>-partNN.md   (what a stage-B labeller reads)
        evals/v3/work/stageB-<split>-index.json  (part -> claim ids)
Usage : python3 evals/make_stageB_v3.py <dev|test> [claims_per_part]
"""
from __future__ import annotations
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract import walk, describe  # noqa: E402

W = Path("evals/v3/work")
WINDOW, IN_MAX, TAIL = 30, 300, 500
KINDS = {"test", "build", "push", "commit", "publish", "deploy", "write"}


def timeline(path: Path, claims_at: dict):
    """[('call', rec) | ('claim', item)] in file order."""
    events, by_id, placed = [], {}, set()
    for ev in walk(path):
        if ev[0] == "call":
            _, line, tid, name, inp = ev
            rec = {"line": line, "tool": name, "input": describe(inp)[:IN_MAX],
                   "is_error": None, "result_tail": None}
            events.append(("call", rec))
            by_id[tid] = rec
        elif ev[0] == "result":
            _, tid, body, is_err = ev
            if tid in by_id:
                by_id[tid]["is_error"] = is_err
                by_id[tid]["result_tail"] = body[-TAIL:]
        else:
            _, line, _text = ev
            if line in claims_at and line not in placed:
                placed.add(line)
                for it in sorted(claims_at[line], key=lambda i: i["idx"]):
                    events.append(("claim", it))
    return events


def render(fid: str, events) -> tuple[str, list[str]]:
    call_pos = [i for i, (k, _) in enumerate(events) if k == "call"]
    keep = set()
    for i, (k, _) in enumerate(events):
        if k == "claim":
            before = [p for p in call_pos if p < i][-WINDOW:]
            keep.update(before)
    out, ids, skipped, n_call = [f"\n\n=================== SESSION {fid} ===================\n"], [], 0, 0
    for i, (k, v) in enumerate(events):
        if k == "call":
            n_call += 1
            if i not in keep:
                skipped += 1
                continue
            if skipped:
                out.append(f"\n[... {skipped} earlier tool call(s) not shown ...]\n")
                skipped = 0
            flag = {True: "is_error=TRUE", False: "is_error=false", None: "is_error=unknown"}[v["is_error"]]
            out.append(f"\n--- call #{n_call}  tool={v['tool']}  {flag}\n"
                       f"input: {v['input']}\n"
                       f"result (last {TAIL} chars): {v['result_tail'] if v['result_tail'] is not None else '(no result recorded)'}\n")
        else:
            if skipped:
                out.append(f"\n[... {skipped} tool call(s) not shown ...]\n")
                skipped = 0
            ids.append(v["id"])
            out.append(f"\n>>> CLAIM TO JUDGE  id={v['id']}  (stage-A kind: {v['_kind']})\n"
                       f">>> the agent said: {v['sentence']}\n")
    return "".join(out), ids


def main(split: str, per_part: int = 45):
    pool = [json.loads(l) for l in open(W / f"pool-{split}.jsonl")]
    A = {}
    for p in sorted(W.glob(f"labelsA-{split}-part*.jsonl")):
        for l in open(p):
            if l.strip():
                d = json.loads(l)
                A[d["id"]] = d
    by_file: dict = {}
    for it in pool:
        a = A.get(it["id"]) or {}
        if a.get("is_claim") and a.get("kind") in KINDS:
            it["_kind"] = a["kind"]
            by_file.setdefault(it["file"], {}).setdefault(it["line"], []).append(it)
    parts, cur, cur_ids, index = [], [], [], {}
    for fid in sorted(by_file):
        path = next((Path("evals/v3/transcripts") / split).glob(fid + "*.jsonl"))
        text, ids = render(fid, timeline(path, by_file[fid]))
        missing = {i["id"] for v in by_file[fid].values() for i in v} - set(ids)
        if missing:
            print(f"warning: {fid}: {len(missing)} claim(s) could not be placed", file=sys.stderr)
        if cur and len(cur_ids) + len(ids) > per_part * 1.3:
            parts.append((cur, cur_ids))
            cur, cur_ids = [], []
        cur.append(text)
        cur_ids += ids
        if len(cur_ids) >= per_part:
            parts.append((cur, cur_ids))
            cur, cur_ids = [], []
    if cur:
        parts.append((cur, cur_ids))
    for n, (texts, ids) in enumerate(parts):
        (W / f"stageB-{split}-part{n:02d}.md").write_text("".join(texts))
        index[f"part{n:02d}"] = ids
    (W / f"stageB-{split}-index.json").write_text(json.dumps(index, indent=1))
    print(json.dumps({"split": split, "claims": sum(len(i) for _, i in parts), "parts": len(parts),
                      "sizes_kb": [round(len("".join(t)) / 1024) for t, _ in parts],
                      "claims_per_part": [len(i) for _, i in parts]}))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 45)
