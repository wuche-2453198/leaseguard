"""Offline checks for the four-way API replay and two extra single-item controls."""

from unittest.mock import patch

import pytest

from agent.guidance import PROMPT, decode
from agent.priority import Metrics
from scripts.dispute_poc import (
    LABELS,
    RECORD,
    SUITE,
    capture,
    experiment,
    load,
    playback,
    run,
    score,
)


def test_only_distinct_synthetic_goals_reach_inference(monkeypatch):
    cases = load(SUITE)
    seen = []

    def simulated(prompt, goal, limit, m, decoder):
        assert (prompt, limit, decoder) == (PROMPT, 128, decode)
        seen.append(goal)
        m.outcome = "accepted"
        return decode('{"gap":"none"}')

    monkeypatch.setattr("scripts.dispute_poc.infer", simulated)
    capture(cases)
    assert seen == list(dict.fromkeys(c["goal"] for c in cases))
    assert set(seen) == set(load(RECORD)["attempts"])


def test_reject_invalid_or_mismatched_recordings():
    record = load(RECORD)
    with pytest.raises(ValueError):
        playback({**record, "promptSha256": "stale"})
    goal = next(iter(record["attempts"]))
    record["attempts"][goal]["plan"] = {"gap": "none", "extra": True}
    with pytest.raises(RuntimeError):
        playback(record)(PROMPT, goal, 128, Metrics(), decode)


def test_score_distinguishes_unrelated_materials_and_unknown_topics():
    labels = load(LABELS)
    rows = {
        "A1": {"route": labels["A1"]["route"], "finding": "仅有墙面清洁"},
        "D1": {"route": []},
    }
    assert score(rows, labels) == dict(scored=1, route=1, grounded=0, outside=1, unrelated=0)


def test_replay_is_offline_and_keeps_review_under_user_control():
    result = experiment(load(RECORD))
    assert len(result["results"]) == 4
    for rows in result["results"].values():
        assert len(rows) == 13
        assert rows["C2"]["depositFen"] is None
        assert rows["E1"]["handoffs"] == [
            [],
            ["queued", "user_request"],
            ["withdrawn", "user_request"],
        ]
        assert rows["E2"]["handoffs"] == [["queued", "litigation"]]
    model = result["results"]["provider_case"]
    assert model["A1"]["replies"] == [
        ["invoice", "missing", "asking"],
        ["breakdown", "available", "available"],
    ]
    assert model["A2"]["route"] == []
    assert model["B1"]["replies"][-1][-1] == "unresolved"
    assert model["C1"]["route"][2:] == ["transfer"]


@pytest.mark.parametrize("case_id", ["A4", "F2"])
def test_when_only_requested_item_is_visible(client_for, monkeypatch, case_id):
    # A separate control, outside the scored suite. Only remove the unrelated item.
    c = next(c for c in load(SUITE) if c["id"] == case_id)
    if case_id == "A4":
        c["gaps"].remove("卧室窗帘入住对照")
    else:
        c["claims"] = [row for row in c["claims"] if row[0] != "维修水管"]
    monkeypatch.setenv("LG_PLANNER", "provider")
    with (
        client_for("all") as client,
        patch("agent.provider.complete", side_effect=AssertionError("unexpected network")),
        patch("agent.guidance.infer", playback(load(RECORD))),
    ):
        assert run(client, c, True)["route"] == []
