import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import kl_lib


def test_parse_identifier():
    p = kl_lib.parse_identifier(
        "in.gazette.keralacompose.2024-12-19.extraordinary-36298")
    assert p == {"date": "2024-12-19", "type": "extraordinary",
                 "search_pdf_id": "36298"}
    assert kl_lib.parse_identifier("in.gazette.other.2024-01-01.x-1") is None


def test_description_fields():
    desc = ("Gazette Type: Extraordinary Gazette Number: 4023 Date: 2024-12-19 "
            "Department: Ayush Department Subject: select list for promotion "
            "Office: Ayush (B) Department Gazette Source: URL")
    d = kl_lib.parse_ia_description(desc)
    assert d["type"] == "Extraordinary"
    assert d["issue_no"] == "4023"
    assert d["department"] == "Ayush Department"
    assert d["subject"] == "select list for promotion"
    assert d["office"] == "Ayush (B) Department"


def test_ia_doc_rows():
    doc = {"identifier": "in.gazette.keralacompose.2026-11-10.ordinary-52265",
           "date": "2026-11-10T00:00:00Z",
           "description": ("Gazette Type: Ordinary Gazette Number: 45 "
                           "Date: 2026-11-10 Department: Revenue Department "
                           "Part Number: Part III Gazette Source: URL")}
    fam, row = kl_lib.ia_doc_to_row(doc)
    assert fam == "ordinary"
    assert row["Part"] == "Part III"
    assert row["Search PDF ID"] == "52265"
    assert row["Compose URL"].endswith("searchpdfid=52265&hiddenradiovalue="
                                        "&organizationvalue=&eognohdn=&eogdatehdn=")
    assert list(row.keys()) == kl_lib.ORDINARY_COLUMNS


def test_merge_never_shrinks_and_disk_wins():
    existing = [{"Search PDF ID": "1", "Date": "2024-01-01",
                 "Archived URL": "https://web.archive.org/x"}]
    fresh = [{"Search PDF ID": "1", "Date": "2024-01-01", "Archived URL": ""},
             {"Search PDF ID": "2", "Date": "2024-01-02"}]
    merged, added = kl_lib.merge_by_key(existing, fresh)
    assert len(merged) == 2 and added == 1
    assert [r for r in merged if r["Search PDF ID"] == "1"][0][
        "Archived URL"] == "https://web.archive.org/x"


def test_compose_url_empty_id():
    assert kl_lib.compose_search_url("") == ""
