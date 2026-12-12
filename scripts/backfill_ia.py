#!/usr/bin/env python3
"""Backfill the Kerala Gazette index from the Internet Archive.

The JaiGyan collection (uploader Sushant Sinha) already archives compose
PDFs as in.gazette.keralacompose.<date>.<type>-<searchpdfid> with
department/subject metadata in the description. This reads that metadata
through IA's scrape API (cursor-paginated, no key needed) and writes
data/OrdinaryGazattes_<year>.csv + data/ExtraOrdinaryGazattes_<year>.csv,
merged on Search PDF ID so re-runs never shrink the dataset or drop
Wayback columns accumulated on disk.

Usage: python3 scripts/backfill_ia.py [--years 2024,2025] [--out data]
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import kl_lib

FIELDS = "identifier,date,title,description"


def ia_query(year=None):
    q = "identifier:in.gazette.keralacompose*"
    if year:
        q = f"identifier:in.gazette.keralacompose.{year}*"
    return q


def fetch_all(year=None, count=1000):
    """Yield IA docs via the scrape API cursor. count>=100 is required."""
    cursor = None
    total = None
    while True:
        params = [("q", ia_query(year)), ("fields", FIELDS),
                  ("count", str(count))]
        if cursor:
            params.append(("cursor", cursor))
        url = ("https://archive.org/services/search/v1/scrape?"
               + urllib.parse.urlencode(params))
        req = urllib.request.Request(url, headers={"User-Agent": kl_lib.USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
        total = data.get("total", total)
        for doc in data.get("items", []):
            yield doc
        cursor = data.get("cursor")
        if not cursor or not data.get("items"):
            break
    return total


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--years", help="comma list, e.g. 2024,2025 (default: all)")
    ap.add_argument("--out", default="data")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    years = [int(y) for y in args.years.split(",")] if args.years else None
    by_year = {}   # (family, year) -> [rows]
    seen = 0
    for doc in fetch_all():
        family, row = kl_lib.ia_doc_to_row(doc)
        if not row:
            continue
        year = int(row["Date"][:4]) if row["Date"][:4].isdigit() else None
        if year is None or (years and year not in years):
            continue
        by_year.setdefault((family, year), []).append(row)
        seen += 1
    print(f"IA docs parsed: {seen}")

    for news in sorted(by_year):
        family, year = news
        cols = (kl_lib.ORDINARY_COLUMNS if family == "ordinary"
                else kl_lib.EXTRAORDINARY_COLUMNS)
        path = os.path.join(args.out, f"{family.capitalize()}Gazattes_{year}.csv")
        # Ordinary file name keeps TN-style spelling? No: use clear names.
        if family == "ordinary":
            path = os.path.join(args.out, f"OrdinaryGazattes_{year}.csv")
        else:
            path = os.path.join(args.out, f"ExtraOrdinaryGazattes_{year}.csv")
        existing = kl_lib.read_rows(path, cols) if os.path.exists(path) else []
        merged, added = kl_lib.merge_by_key(existing, by_year[news])
        kl_lib.write_rows(path, merged, cols)
        n, first, last = kl_lib.coverage(merged)
        print(f"{path}: {n} documents (+{added} new), {first}..{last}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
