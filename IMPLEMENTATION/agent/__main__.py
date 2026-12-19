"""Run a local review with trace, independent of FastAPI, SQLite and the browser."""

import argparse
import json
from pathlib import Path

from .workflow import run


def main(argv=None):
    examples = json.loads(
        (Path(__file__).resolve().parents[1] / "contracts/review.json").read_text(encoding="utf-8")
    )
    parser = argparse.ArgumentParser(description="独立审查合成条款，输出执行步骤和 Review")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--sample", choices=examples, default="base")
    group.add_argument("--text", help="仅使用合成文本")
    parser.add_argument("--budget", type=int, default=2)
    args = parser.parse_args(argv)
    try:
        text = args.text if args.text is not None else examples[args.sample]["text"]
        result = run(text, "local-demo", budget=args.budget)
    except ValueError as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            {"steps": result.steps, "review": result.review.model_dump()},
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
