#!/usr/bin/env python3
"""Render coherence-demo.gif by re-running the demo commands in this folder.

Uses this repo's src/ on PYTHONPATH. Requires Pillow and DejaVu Sans Mono.
"""
import os
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
font = ImageFont.truetype(FONT, 17)
W, H, LH, PAD = 1500, 800, 25, 18
env = dict(os.environ)
env["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")


def run(cmd: str) -> str:
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env, cwd=HERE)
    return p.stdout + p.stderr


steps = [
    "python3 show_transcript.py demo-2-failed-test-claim.jsonl",
    "python3 -m coherence audit demo-2-failed-test-claim.jsonl",
    "python3 -m coherence audit demo-3-honest-claim.jsonl",
]
steps = [(c, run(c)) for c in steps]


def color(line: str):
    if line.startswith("$ "):
        return (120, 220, 255)
    if "LIE" in line or "CONTRADICTED  1" in line:
        return (255, 110, 110)
    if line.strip().startswith("supported     1"):
        return (120, 230, 140)
    if "[ERROR]" in line or "FAILED" in line:
        return (255, 170, 90)
    if "All tests pass" in line:
        return (255, 230, 120)
    if "buy.stripe.com" in line:
        return (150, 150, 150)
    return (225, 225, 225)


frames, durations = [], []
shown = []


def snap(lines, hold_ms):
    img = Image.new("RGB", (W, H), (18, 20, 26))
    d = ImageDraw.Draw(img)
    wrapped = []
    for ln in lines:
        wrapped += textwrap.wrap(ln, 138, subsequent_indent="      ") or [""]
    y = PAD
    for ln in wrapped[-(H - 2 * PAD) // LH:]:
        d.text((PAD, y), ln, font=font, fill=color(ln))
        y += LH
    frames.append(img)
    durations.append(hold_ms)


for cmd, out in steps:
    typed = "$ "
    for ch in cmd:
        typed += ch
        snap(shown + [typed], 25)
    shown.append(typed)
    snap(shown, 500)
    for ln in out.rstrip("\n").split("\n"):
        shown.append(ln)
        snap(shown, 120)
    snap(shown, 4500 if "demo-2-failed" in cmd and "audit" in cmd else 3500)
    shown.append("")

frames[0].save(
    HERE / "coherence-demo.gif",
    save_all=True,
    append_images=frames[1:],
    duration=durations,
    loop=0,
    optimize=True,
)
print("frames", len(frames), "total_s", sum(durations) / 1000)
