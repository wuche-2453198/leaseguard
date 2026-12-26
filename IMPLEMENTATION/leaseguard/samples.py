"""Seed only the missing upstream input for standalone B / C development."""

import json
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from .errors import DomainError
from .schema import Case, Claim, Mode, Review, Snapshot
from .store import Store

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"
PHOTO = ROOT.parent / "DESIGN/ui/leaseline/png/ll-demo-movein-floor.jpg"


def fixture(name: str):
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


def seed_names(mode: Mode) -> list[str]:
    if mode == "b":
        return list(fixture("review.json"))
    if mode == "c":
        return list(fixture("snapshots.json")["cases"])
    return []


def new_case(review: Review, *, sample: bool = False) -> Case:
    # Only the three synthetic claims are initial business inputs. No expected output here.
    claims = [Claim.model_validate(c) for c in fixture("snapshots.json")["claims"]]
    snapshot = Snapshot(
        caseId=review.caseId,
        contractVersion=review.contractVersion,
        inputRev=1,
        evidenceVersion=1,
        reconVersion=None,
        confirmedVersion=None,
        rangeFen=None,
        clauseRef=review.clauseRef,
        evidenceRefs=[],
        gaps=["地板入住对照"],
        nextAction="recalculate",
    )
    return Case(
        review=review, snapshot=snapshot, claims=claims, source="fixture" if sample else "text"
    )


def seed(store: Store, mode: Mode, name: str) -> Case:
    if name not in seed_names(mode):
        raise DomainError("unknown_seed", "当前模式不支持此样例。", 404)
    key = name if mode == "b" else "base"
    review = Review.model_validate(fixture("review.json")[key]["expected"])
    review.caseId = uuid4().hex
    case = new_case(review, sample=True)
    if mode == "c":
        case.snapshot = Snapshot.model_validate(fixture("snapshots.json")["cases"][name])
        case.snapshot.caseId = review.caseId
        if case.snapshot.evidenceRefs:
            raw = PHOTO.read_bytes()
            return store.add(case, photo=raw, digest=sha256(raw).hexdigest())
    return store.add(case)
