#!/usr/bin/env python3
"""Structural gate for the weekly update commit (auto-merge decision).

Looks at the files changed between two commits (default HEAD~1..HEAD) and
fails when the commit could not be a healthy pipeline build:

  * a file is deleted or renamed anywhere (the weekly job only adds icons or
    replaces art for existing names; it never removes one)
  * a path changed outside pokemon/, index.json, pokemon/index.json,
    tools/resolve-manifest.json (the only paths the job stages)
  * an added or modified pokemon/*.png is not exactly 256x256
  * an added or modified pokemon/*.png is fully transparent
  * an added or modified pokemon/*.png has pad < 5 or fill > 246/256

The pad and fill limits are the extremes measured over the whole shipped pack
(18,941 files on 2026-12-24): min pad 5, max fill 0.9609375 (246/256). `_a1`
is measured on the opaque extent (alpha >= 128), everything else on alpha > 20,
as docs/PIPELINE-HOWTO.md section 8 describes. The lower fill band 0.93-0.96
is NOT a gate: 399 shipped icons are legitimately below 0.93.

These checks catch a broken build (blank, wrong size, overflowing). They do not
judge how the art looks.

Usage: python tools/check_pr_icons.py [from_rev [to_rev]]
Exit code: 0 = all clear, 1 = at least one problem (listed on stdout).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ALLOWED_EXACT = {"index.json", "pokemon/index.json", "tools/resolve-manifest.json"}
MIN_PAD = 5
MAX_FILL = 246 / 256


def changed(frm: str, to: str) -> list[tuple[str, str]]:
    out = subprocess.run(
        ["git", "diff", "--name-status", "--no-renames", frm, to],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    rows = []
    for line in out.splitlines():
        status, _, path = line.partition("\t")
        rows.append((status.strip(), path.strip()))
    return rows


def check_icon(path: Path) -> list[str]:
    problems: list[str] = []
    im = Image.open(path)
    if im.size != (256, 256):
        return [f"size {im.size[0]}x{im.size[1]} (need 256x256)"]
    alpha = np.array(im.convert("RGBA"))[:, :, 3]
    thr = 128 if "_a1" in path.stem else 21
    ys, xs = np.where(alpha >= thr)
    if len(xs) == 0:
        return ["fully transparent"]
    left, right = int(xs.min()), int(xs.max())
    top, bottom = int(ys.min()), int(ys.max())
    fill = max(right - left + 1, bottom - top + 1) / 256.0
    pad = min(left, top, 255 - right, 255 - bottom)
    if pad < MIN_PAD:
        problems.append(f"pad {pad} (need >= {MIN_PAD})")
    if fill > MAX_FILL + 1e-9:
        problems.append(f"fill {fill:.4f} (max {MAX_FILL:.4f})")
    return problems


def main() -> int:
    frm = sys.argv[1] if len(sys.argv) > 1 else "HEAD~1"
    to = sys.argv[2] if len(sys.argv) > 2 else "HEAD"
    rows = changed(frm, to)
    failures: list[str] = []
    checked = 0
    for status, path in rows:
        if status not in ("A", "M"):
            failures.append(f"{path}: status {status} (the weekly job never deletes or renames)")
            continue
        is_icon = path.startswith("pokemon/") and path.endswith(".png") and path.count("/") == 1
        if not is_icon and path not in ALLOWED_EXACT:
            failures.append(f"{path}: outside the paths the weekly job stages")
            continue
        if is_icon:
            checked += 1
            for problem in check_icon(ROOT / path):
                failures.append(f"{path}: {problem}")
    added = sum(1 for s, p in rows if s == "A" and p.startswith("pokemon/") and p.endswith(".png"))
    modified = sum(1 for s, p in rows if s == "M" and p.startswith("pokemon/") and p.endswith(".png"))
    print(f"changed files: {len(rows)}  icons added: {added}  icons replaced: {modified}  icons checked: {checked}")
    if failures:
        print(f"GATE FAIL: {len(failures)} problem(s)")
        for f in failures[:60]:
            print("  ", f)
        if len(failures) > 60:
            print(f"   ... and {len(failures) - 60} more")
        return 1
    print("GATE OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
