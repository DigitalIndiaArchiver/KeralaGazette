#!/usr/bin/env python3
"""Dataset guard: after a backfill/refresh, no year file may shrink and
every document must carry a key, a date, and a PDF link. Fails the build
(run in CI) if a scrape silently ate history — the TNGazette lesson."""
import glob
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import kl_lib

ROOT = os.path.join(os.path.dirname(__file__), "..")
FAMILIES = [("OrdinaryGazattes", kl_lib.ORDINARY_COLUMNS),
            ("ExtraOrdinaryGazattes", kl_lib.EXTRAORDINARY_COLUMNS)]


def head_count(rel):
    try:
        out = subprocess.run(["git", "-C", ROOT, "show", f"HEAD:{rel}"],
                             capture_output=True, text=True, timeout=30)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    return max(0, len([ln for ln in out.stdout.splitlines() if ln.strip()]) - 1)


def main():
    problems = []
    for prefix, cols in FAMILIES:
        for path in sorted(glob.glob(os.path.join(ROOT, "data", f"{prefix}_*.csv"))):
            rel = os.path.relpath(path, ROOT)
            rows = kl_lib.read_rows(path, cols)
            if not rows:
                problems.append(f"{rel}: empty")
                continue
            for i, r in enumerate(rows, 1):
                if not kl_lib.row_key(r):
                    problems.append(f"{rel} row {i}: no key")
                if not r["Date"]:
                    problems.append(f"{rel} row {i}: no date")
                if not r["PDF Link"]:
                    problems.append(f"{rel} row {i}: no PDF link")
            prev = head_count(rel)
            if prev is not None and len(rows) < prev:
                problems.append(f"{rel}: shrank {prev} -> {len(rows)}")
    if problems:
        print("\n".join(problems[:50]))
        return 1
    print("dataset guard OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
