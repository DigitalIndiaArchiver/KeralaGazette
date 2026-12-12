#!/usr/bin/env python3
"""Regenerate docs/stats.json from the year CSVs. Run before every commit
so the published site always matches the committed data (TNGazette rule)."""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import kl_lib

ROOT = os.path.join(os.path.dirname(__file__), "..")


def year_stats(path, cols):
    rows = kl_lib.read_rows(path, cols)
    n, first, last = kl_lib.coverage(rows)
    issues = len({r["Issue No"] for r in rows if r["Issue No"]})
    return {"year": int(os.path.basename(path).rsplit("_", 1)[1][:4]),
            "documents": n, "issues": issues,
            "first_date": first, "last_date": last}


def main():
    stats = {"generated_at": str(kl_lib.today_ist()),
             "totals": {"documents": 0, "ordinary": 0, "extraordinary": 0},
             "ordinary_years": [], "extraordinary_years": []}
    latest = None
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "OrdinaryGazattes_*.csv"))):
        s = year_stats(path, kl_lib.ORDINARY_COLUMNS)
        stats["ordinary_years"].append(s)
        stats["totals"]["ordinary"] += s["documents"]
        if s["last_date"] and (latest is None or s["last_date"] > latest["last_date"]):
            rows = kl_lib.read_rows(path, kl_lib.ORDINARY_COLUMNS)
            top = max((int(r["Issue No"]) for r in rows if r["Issue No"].isdigit()),
                      default=0)
            latest = {"year": s["year"], "issue": top, "last_date": s["last_date"]}
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "ExtraOrdinaryGazattes_*.csv"))):
        s = year_stats(path, kl_lib.EXTRAORDINARY_COLUMNS)
        stats["extraordinary_years"].append(s)
        stats["totals"]["extraordinary"] += s["documents"]
    stats["totals"]["documents"] = (stats["totals"]["ordinary"]
                                    + stats["totals"]["extraordinary"])
    stats["latest_ordinary"] = latest
    out = os.path.join(ROOT, "docs", "stats.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"wrote {out}: {stats['totals']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
