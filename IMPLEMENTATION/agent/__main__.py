"""Local synthetic case runner, no HTTP server or DB required."""

import argparse
import json
from pathlib import Path

from contracts.orchestration import Event, Facts, RequestHandoff, ResolveDeposit

from .priority import for_goal
from .workflow import advance, run, start


def main(argv=None):
    root = Path(__file__).resolve().parents[1] / "contracts"
    examples = json.loads((root / "review.json").read_text(encoding="utf-8"))
    examples["conflict"] = json.loads((root / "agent-fixture.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description="独立回放合成案件，只输出决策，不执行后端核算")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--sample", choices=examples, default="base")
    group.add_argument("--text", help="仅使用合成文本")
    parser.add_argument("--budget", type=int, choices=range(9))
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--choose", help="确认候选编号，例如 opt-2")
    parser.add_argument("--dispute-fen", type=int, help="合成争议金额（分）")
    parser.add_argument("--request-handoff", action="store_true")
    parser.add_argument("--goal", help="仅填合成诉求，最多 120 字，不影响金额和交接判断")
    parser.add_argument("--planner", choices=["rules", "provider"], default="rules")
    args = parser.parse_args(argv)
    if args.goal is not None and not 1 <= len(args.goal.strip()) <= len(args.goal) <= 120:
        parser.error("请填写 1 至 120 字的合成诉求。")
    text = args.text if args.text is not None else examples[args.sample]["text"]
    try:
        if args.baseline:
            if (
                args.choose
                or args.request_handoff
                or args.dispute_fen is not None
                or args.goal
                or args.planner == "provider"
            ):
                parser.error("固定对照不处理后续事件或争议金额。")
            old = run(text, "local-demo", budget=2 if args.budget is None else args.budget)
            output = {"steps": old.steps, "review": old.review.model_dump()}
        else:
            facts = None
            if args.dispute_fen is not None:
                facts = Facts(disputeAmountFen=args.dispute_fen, disputeRef="合成争议清单")
            planner = for_goal(args.goal, args.planner)
            d = start(
                text,
                "local-demo",
                "run-1",
                Event(kind="review_started", now=0, facts=facts),
                planner=planner,
                budget=8 if args.budget is None else args.budget,
            )
            if args.request_handoff:
                d = advance(
                    d,
                    RequestHandoff(
                        action="request_handoff",
                        requestId="ask",
                        runId=d.agent.runId,
                        inputRev=d.inputRev,
                        expectedProgressRev=d.progressRev,
                    ),
                    now=1,
                )
            if args.choose:
                d = advance(
                    d,
                    ResolveDeposit(
                        action="resolve_deposit",
                        requestId="choose",
                        runId=d.agent.runId,
                        inputRev=d.inputRev,
                        expectedProgressRev=d.progressRev,
                        todoId="deposit-1",
                        optionId=args.choose,
                    ),
                    now=2,
                )
            output = d.model_dump()
            if hasattr(planner, "metrics"):
                output["inference"] = vars(planner.metrics)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
