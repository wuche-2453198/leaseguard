"""Check agreement between synthetic examples only. No application code is executed."""

import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def read(filename):
    return json.loads((BASE / filename).read_text(encoding="utf-8"))


def check():
    review = read("review.json")
    data = read("snapshots.json")
    cases = data["cases"]
    requests = read("requests.json")
    assert set(review) == {"base", "changed", "missing", "negative", "uncertain"}
    for key, sample in review.items():
        fields = sample["expected"]
        assert fields["clauseRef"] in sample["text"], key
        assert fields["risk"] == {"negative": "clear", "uncertain": "review"}.get(key, "hit"), key
        if key == "missing":
            assert fields["depositRef"] is None and fields["depositFen"] is None, key
        else:
            assert fields["depositRef"] in sample["text"], key
            assert f"{fields['depositFen'] // 100:,} 元" in fields["depositRef"], key

    amounts = {c["support"]: c["amountFen"] for c in data["claims"]}
    for key, target in [("base", [420000, 500000]), ("changed", [450000, 530000])]:
        high = review[key]["expected"]["depositFen"] - amounts["full"]
        assert [high - amounts["partial"], high] == target, key
    for name, s in cases.items():
        assert s["caseId"] == review["base"]["expected"]["caseId"], name
        assert s["evidenceVersion"] == s["inputRev"], name
        assert s["rangeFen"] == (None if name == "pending" else [420000, 500000]), name
        assert s["confirmedVersion"] == {"v1": 1, "v2": 2}.get(name), name
        assert bool(s["gaps"]) == (name == "v1"), name
        assert bool(s["evidenceRefs"]) == (name != "v1"), name

    assert len({r["id"] for r in requests}) == len(requests) == 10
    for request in requests:
        s = cases[request["snapshot"]]
        if request["inputRev"] != s["inputRev"] or request["reconVersion"] != s["reconVersion"]:
            reason = "stale"
        elif s["confirmedVersion"] is None:
            reason = "unconfirmed"
        elif not request["checksComplete"]:
            reason = "unchecked"
        elif not request["integrityOK"]:
            reason = "integrity"
        else:
            reason = "ok"
        assert request["expected"] == {"allowed": reason == "ok", "reason": reason}, request["id"]
    print(
        f"Fixtures consistent: {len(review)} inputs, {len(cases)} snapshots, {len(requests)} operations. No service tested."
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so that assertions are enabled.")
    check()
