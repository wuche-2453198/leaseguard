"""Export the merged API spec including the B/C-only seed endpoint; check it in CI."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from leaseguard.app import create_app  # noqa: E402


def spec():
    schema = create_app().openapi()
    extra = create_app("b").openapi()
    schema["paths"]["/api/v1/samples/{name}"] = extra["paths"]["/api/v1/samples/{name}"]
    return json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = ROOT / "contracts/openapi.json"
    if args.check:
        if target.read_text(encoding="utf-8") != spec():
            sys.exit(
                "OpenAPI changed. Run uv run --locked python scripts/contracts.py and npm --prefix web run types"
            )
    else:
        target.write_text(spec(), encoding="utf-8", newline="\n")
