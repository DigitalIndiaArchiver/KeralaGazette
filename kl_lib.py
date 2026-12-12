"""Shared helpers for the Kerala Gazette archiver.

Pure parsing/merging functions, stdlib only, so every script here runs with
nothing installed beyond Python itself. Modeled on TNGazette's tn_lib.py.
"""
import csv
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

BASE_URL = "https://compose.kerala.gov.in/"
USER_AGENT = "KeralaGazette Archiver (github.com/DigitalIndiaArchiver/KeralaGazette)"
IA_PREFIX = "in.gazette.keralacompose."

ORDINARY_COLUMNS = [
    "Date", "Issue No", "Vol", "Part", "Department", "Office", "Subject",
    "PDF Link", "Compose URL", "Search PDF ID", "IA Identifier",
    "IA URL", "Archived URL", "Archived Date",
]
EXTRAORDINARY_COLUMNS = [
    "Date", "Issue No", "Vol", "Department", "Office", "Subject",
    "PDF Link", "Compose URL", "Search PDF ID", "IA Identifier",
    "IA URL", "Archived URL", "Archived Date",
]

_IDENT = re.compile(
    r"^in\.gazette\.keralacompose\.(\d{4}-\d{2}-\d{2})\.(ordinary|extraordinary)-(\d+)$")


def today_ist():
    """Today in IST. Year files and latest-issue windows are IST; the host
    clock is UTC, so 00:00-05:29 UTC is already a new day there."""
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).date()


def parse_identifier(identifier):
    """in.gazette.keralacompose.2024-12-19.extraordinary-36298 ->
    dict(date, type, search_pdf_id) or None."""
    m = _IDENT.match(identifier or "")
    if not m:
        return None
    return {"date": m.group(1), "type": m.group(2), "search_pdf_id": m.group(3)}


def ia_url(identifier):
    return f"https://archive.org/details/{identifier}" if identifier else ""


def ia_download_url(identifier):
    return f"https://archive.org/download/{identifier}" if identifier else ""


def compose_search_url(search_pdf_id):
    """The public search-result download URL for a compose PDF row ID.

    Verified 2026-12-12: needs only a JSESSIONID from GET /home.jsp; returns
    application/pdf. This is the URL the IA uploader embeds as 'Gazette
    Source', with searchpdfid == the trailing number of the IA identifier.
    """
    if not search_pdf_id:
        return ""
    qs = ("gztnotemp=&gztyeartemp=&partdeptId=&partid=&department="
          "&part1id=&part1aid=&part1bid=&part2id=&part3id=&part4id="
          f"&searchpdfid={quote(str(search_pdf_id))}"
          "&hiddenradiovalue=&organizationvalue=&eognohdn=&eogdatehdn=")
    return BASE_URL + "kgSearchfiledownloadpdf?" + qs


def _field(desc, label):
    """Pull 'Label: value' out of IA's flattened description text.

    Description arrives space-flattened from advancedsearch, e.g.
    'Gazette Type: Extraordinary Gazette Number: 4023 Date: 2024-12-19
    Department: Ayush Department Subject: ... Office: ... Gazette Source: URL'.
    The known labels delimit each value; volume is not in the description.
    """
    labels = ["Gazette Type", "Gazette Number", "Date", "Department",
              "Part Number", "Subject", "Office", "Gazette Source"]
    if not desc or label not in desc:
        return ""
    tail = desc.split(label + ":", 1)[1]
    cut = len(tail)
    for other in labels:
        if other == label:
            continue
        i = tail.find(" " + other + ":")
        if i != -1:
            cut = min(cut, i)
    return tail[:cut].strip()


def parse_ia_description(desc):
    return {
        "type": _field(desc, "Gazette Type"),
        "issue_no": _field(desc, "Gazette Number"),
        "department": _field(desc, "Department"),
        "part": _field(desc, "Part Number"),
        "subject": _field(desc, "Subject"),
        "office": _field(desc, "Office"),
    }


def ia_doc_to_row(doc):
    """One IA advancedsearch/scrape doc -> (family, row dict honoring the
    family's column contract). family is 'ordinary' or 'extraordinary'."""
    ident = doc.get("identifier", "")
    parsed = parse_identifier(ident)
    if not parsed:
        return None, None
    d = parse_ia_description(doc.get("description", ""))
    date = (doc.get("date") or parsed["date"])[:10]
    row = {
        "Date": date,
        "Issue No": d["issue_no"],
        "Vol": "",
        "Department": d["department"],
        "Office": d["office"],
        "Subject": d["subject"],
        "PDF Link": ia_download_url(ident),
        "Compose URL": compose_search_url(parsed["search_pdf_id"]),
        "Search PDF ID": parsed["search_pdf_id"],
        "IA Identifier": ident,
        "IA URL": ia_url(ident),
        "Archived URL": "",
        "Archived Date": "",
    }
    if parsed["type"] == "ordinary":
        # Keep ORDINARY_COLUMNS order (Part after Vol).
        row2 = {}
        for c in ORDINARY_COLUMNS:
            row2[c] = d["part"] if c == "Part" else row.get(c, "")
        return "ordinary", row2
    return "extraordinary", row


def read_rows(path, columns):
    """Read a year CSV through the column contract. Lifts csv's per-field
    cap (subjects can be long), strips NUL/CR, drops blank rows."""
    csv.field_size_limit(2**31 - 1)
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        out = []
        for raw in csv.DictReader(f):
            row = {c: (raw.get(c) or "").replace("\x00", "").replace("\r", "")
                   for c in columns}
            if any(row.values()):
                out.append(row)
        return out


def write_rows(path, rows, columns):
    csv.field_size_limit(2**31 - 1)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: (r.get(c) or "") for c in columns})


def row_key(row):
    """Document identity: the compose searchpdfid when known (stable across
    sources), else the IA identifier, else the compose URL."""
    return (row.get("Search PDF ID") or row.get("IA Identifier")
            or row.get("Compose URL") or "").strip()


def merge_by_key(existing, fresh):
    """Merge fresh rows into existing ones. On-disk rows win (they carry
    Archived URL/Date), so a re-scrape never loses Wayback columns.
    Rows with an empty key are never collapsed into each other."""
    merged = {}
    anon = []
    for r in existing:
        k = row_key(r)
        if k and k not in merged:
            merged[k] = r
        elif not k:
            anon.append(r)
    added = 0
    for r in fresh:
        k = row_key(r)
        if not k:
            anon.append(r)
            added += 1
        elif k not in merged:
            merged[k] = r
            added += 1
    rows = list(merged.values()) + anon
    rows.sort(key=lambda r: (r.get("Date", ""), r.get("Issue No", "").zfill(6),
                             r.get("Search PDF ID", "")))
    return rows, added


def coverage(rows):
    """(count, first_date, last_date) for stats/guards."""
    dates = sorted(r["Date"] for r in rows if r.get("Date"))
    return len(rows), (dates[0] if dates else ""), (dates[-1] if dates else "")
