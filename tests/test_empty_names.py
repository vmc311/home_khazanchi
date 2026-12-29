"""A transfer without a person must never be shown as "nan"."""
from core import asker, db


def test_an_empty_person_stays_empty(book):
    base = {"kind": "transfer", "amount": 100, "category": "", "merchant": "", "note": "",
            "member": "Me", "spent_on": "2026-12-01"}
    db.add([{**base, "to_member": "Partner"}, base, {**base, "spent_on": "2026-12-02"}],
           "text", "Me", book)
    entries = db.load_entries(book)
    assert sorted(str(x) for x in entries.to_member) == ["None", "None", "Partner"]
    assert "nan" not in [asker._payee(r) for r in entries.itertuples()]
