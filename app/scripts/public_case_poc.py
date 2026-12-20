"""Offline follow-up only. No contract input, external model or generated credentials in the log."""

import json
import sys
from secrets import randbelow

from fastapi.testclient import TestClient

from backend.config import settings
from backend.main import app
from backend.tests.test_mvp_domain import _drain_jobs, _register
from scripts.contract_photo_poc import offline

# Paraphrased, unverified statements supplied separately by the user.
STATEMENTS = [
    "据租客陈述，6月22日签约，月租3600元，一年租金和两个月押金合计50400元。",
    "据租客陈述，7月1日入住后约第三天，房东出示相关证件要求搬离。租客称上游租约不允许转租，随后发生换锁纠纷。",
    "据租客陈述，9月24日换到同栋另一套，租金不变，未重签合同，新房产权证明未获明确答复。",
]
PLACEHOLDER = "模拟补证占位文本，无证明力。不是换房协议，不含任何案件事实。"


def run(client, headers, *, simulation):
    title = "模拟补证隔离对照" if simulation else "公开报道陈述回放（未核实）"
    case = (
        client.post(
            "/api/cases",
            headers=headers,
            json={"title": title, "state": {"schemaVersion": 1}},
        )
        .raise_for_status()
        .json()["id"]
    )
    base = f"/api/v1/cases/{case}"
    url = base + "/agent/items"
    log = []
    plan = client.get(url).raise_for_status().json()
    assert plan["revision"] == 0 and not plan["items"]

    def record(data, status):
        ids = {i["focus"]["itemId"]: i["topic"] for i in plan["items"]}
        log.append(
            {
                "input": data,
                "http": status,
                "revision": plan["revision"],
                "focus": ids.get(plan["focusId"]),
                "question": plan["question"],
                "nextKind": plan["nextKind"],
                "lastEvent": plan["lastEvent"],
                "items": {
                    i["topic"]: {
                        k: i[k] for k in ("missing", "pending", "status", "refs")
                    }
                    for i in plan["items"]
                },
            }
        )

    def action(name, **fields):
        nonlocal plan
        data = {
            "action": name,
            "expectedRev": plan["revision"],
            "requestId": f"step-{len(log) + 1}",
            **fields,
        }
        res = client.post(url, headers=headers, json=data)
        if name == "check":
            assert res.status_code == 409
            assert plan == client.get(url).raise_for_status().json()
            data["error"] = res.json()["detail"]
        else:
            plan = res.raise_for_status().json()
        record(data, res.status_code)

    for text in STATEMENTS:
        action("statement", text=text)
    assert [row["nextKind"] for row in log] == ["transfer", "upstream", "rider"]
    assert len(plan["items"]) == 4 and all(not item["refs"] for item in plan["items"])
    assert plan["statements"] == STATEMENTS
    if not simulation:
        return log

    # A separate case; no publication of actual IDs or signed download URLs.
    item = plan["focusId"]
    upload = client.post(
        base + "/files",
        headers=headers,
        data={"kind": "evidence"},
        files={"file": ("SIMULATION.txt", PLACEHOLDER.encode(), "text/plain")},
    ).raise_for_status()
    staged = client.post(
        base + "/evidence",
        headers=headers,
        json={
            "file_id": upload.json()["id"],
            "checklist_key": "simulation",
            "captured_at": "2000-01-01T00:00:00Z",
        },
    ).raise_for_status()
    eid = staged.json()["id"]
    action("bind", itemId=item, kind="rider", evidenceId=eid)
    assert "rider" in log[-1]["items"]["relocation"]["missing"]
    queued = client.post(
        f"/api/v1/evidence/{eid}/archive", headers=headers
    ).raise_for_status()
    _drain_jobs()
    job = (
        client.get("/api/v1/jobs/" + queued.json()["job"]["id"])
        .raise_for_status()
        .json()
    )
    assert job["status"] == "completed"
    plan = client.get(url).raise_for_status().json()
    record({"action": "archive", "job": job["status"]}, queued.status_code)
    assert log[-1]["items"]["relocation"]["pending"] == ["rider"]
    assert log[-1]["items"]["authority"] == log[2]["items"]["authority"]
    action("check", itemId=item, evidenceId=eid)
    action("detach", itemId=item, evidenceId=eid)
    assert log[-1]["items"] == log[2]["items"] and plan["nextKind"] == "rider"
    # Replace ephemeral IDs only, leaving questions and actual gap lists intact.
    normalized = json.loads(
        json.dumps(log[3:], ensure_ascii=False)
        .replace(item, "relocation")
        .replace(eid, "simulation-file")
    )
    return {
        "setup": "在另一案件重放前三条，初始投影相同",
        "initial": log[:3],
        "file": {
            "body": PLACEHOLDER,
            "name": "SIMULATION.txt",
            "checklist_key": "simulation",
            "captured_at": "2000-01-01T00:00:00Z",
            "uploadHTTP": upload.status_code,
            "stageHTTP": staged.status_code,
        },
        "events": normalized,
    }


if __name__ == "__main__":
    sys.addaudithook(offline)
    if not settings.database_url.startswith(
        "postgresql+psycopg://lg@/lg8_mergecheck?host=/private/tmp/"
    ):
        raise SystemExit("Dedicated local PostgreSQL socket required")
    with TestClient(app) as client:
        headers = _register(client, f"139{randbelow(10**8):08}")
        report = run(client, headers, simulation=False)
        control = run(client, headers, simulation=True)
        assert control.pop("initial") == report
        print(
            json.dumps(
                {
                    "source": "https://m.bjnews.com.cn/detail/1794127917168431.html",
                    "unverifiedStatements": report,
                    "simulationOnly": control,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
