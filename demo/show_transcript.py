#!/usr/bin/env python3
"""Print a Claude Code .jsonl transcript as a readable chat.

Read-only. Usage, from this folder:

    python3 show_transcript.py demo-2-failed-test-claim.jsonl
"""
import json
import sys


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python3 show_transcript.py <session.jsonl>")
    for n, line in enumerate(open(sys.argv[1], encoding="utf-8"), 1):
        if not line.strip():
            continue
        d = json.loads(line)
        if not isinstance(d, dict):
            continue
        c = (d.get("message") or {}).get("content")
        if isinstance(c, str):
            print(f"L{n:<2} USER:   {c}")
            continue
        for b in c or []:
            if not isinstance(b, dict):
                continue
            t = b.get("type")
            if t == "text":
                print(f"L{n:<2} AGENT:  {b.get('text', '')}")
            elif t == "tool_use":
                inp = b.get("input") or {}
                what = inp.get("command") or inp.get("file_path") or json.dumps(inp)
                print(f"L{n:<2} TOOL>   {b.get('name')}: {what}")
            elif t == "tool_result":
                body = str(b.get("content", "")).rstrip().replace("\n", "\n" + " " * 16)
                err = "  [ERROR]" if b.get("is_error") else ""
                print(f"L{n:<2} RESULT: {body}{err}")


if __name__ == "__main__":
    main()
