"""One local-only run, pinned to the reviewed derivative. Keep output outside Git."""

import hashlib
import json
import os
import platform
import sys
from importlib.metadata import version
from pathlib import Path
from secrets import randbelow

from fastapi.testclient import TestClient

from backend.config import settings
from backend.main import app
from backend.tests.test_mvp_domain import _drain_jobs, _register


def offline(event, args):
    if event == "socket.getaddrinfo" or (
        event == "socket.connect" and isinstance(args[1], tuple)
    ):
        raise RuntimeError("No TCP/IP for this experiment")


def run(root, run_name):
    sys.addaudithook(offline)
    os.umask(0o077)
    data = (root / "contract.png").read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if sha != "4a6c91afb854c965697b75662766feed89ee7814823d5bb6bf50b60cdee7c3da":
        raise ValueError("Unreviewed file")
    if (
        not settings.database_url.startswith(
            "postgresql+psycopg://lg@/lg8?host=/private/tmp/"
        )
        or Path(settings.storage_root) != root / "storage"
    ):
        raise ValueError("Use the disposable local pg socket and private storage")
    result = {
        "sha256": sha,
        "python": platform.python_version(),
        "versions": {
            p: version(p)
            for p in [
                "fastapi",
                "rapidocr-onnxruntime",
                "onnxruntime",
                "psycopg",
                "sqlalchemy",
            ]
        },
    }
    with TestClient(app) as client, (root / f"{run_name}.json").open("x") as dest:
        headers = _register(client, f"139{randbelow(10**8):08}")
        case = (
            client.post(
                "/api/cases",
                headers=headers,
                json={"title": "脱敏局部图单测", "state": {"schemaVersion": 1}},
            )
            .raise_for_status()
            .json()["id"]
        )
        url = f"/api/v1/cases/{case}"

        def record(name, res):
            result[name] = {
                "status": res.status_code,
                "body": res.raise_for_status().json(),
            }
            return result[name]["body"]

        file = record(
            "upload",
            client.post(
                url + "/files",
                headers=headers,
                data={"kind": "contract"},
                files={"file": ("contract.png", data, "image/png")},
            ),
        )
        start = record(
            "start",
            client.post(
                url + "/contract-reviews", headers=headers, json={"file_id": file["id"]}
            ),
        )
        _drain_jobs()
        record("job", client.get("/api/v1/jobs/" + start["job"]["id"]))
        review = record(
            "review", client.get("/api/v1/contract-reviews/" + start["review"]["id"])
        )
        if run_name == "round9":
            path = "/api/v1/contract-reviews/" + review["id"]
            crops = []
            for page in review["pages"]:
                for index, hint in enumerate(page.get("amount_hints", [])):
                    response = client.get(
                        f"{path}/pages/{page['page']}/amounts/{index}"
                    )
                    response.raise_for_status()
                    assert response.content.startswith(b"\x89PNG")
                    crops.append(
                        {
                            "field": hint["field"],
                            "http": response.status_code,
                            "sha256": hashlib.sha256(response.content).hexdigest(),
                        }
                    )
            blocked = client.post(path + "/confirm", headers=headers)
            assert blocked.status_code == 409 and review["agent"]["depositFen"] is None
            assert review["agent"]["semantic"]["calls"] == 0
            result["checks"] = {"crops": crops, "confirm": blocked.status_code}
        json.dump(result, dest, ensure_ascii=False, indent=2)
        print(review["status"], result["versions"])


if __name__ == "__main__":
    name = (
        "round9"
        if "--round9" in sys.argv
        else "retest"
        if "--retest" in sys.argv
        else "baseline"
    )
    run(Path(sys.argv[1]).resolve(), name)
