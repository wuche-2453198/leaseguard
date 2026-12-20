/** UI-only replay of the shared fixture. Real decisions are made by the Python engine. */
import type { Case, Schema } from "./src/shared";

export function replay(entry: Case, action: Schema["ResolveDeposit"] | Schema["RequestHandoff"] | Schema["WithdrawHandoff"] | Schema["AdoptHandoff"]) {
  const s = entry.snapshot;
  const a = s.agent;
  if (!a || action.runId !== a.runId || action.expectedProgressRev !== s.progressRev ||
      action.inputRev !== s.inputRev) return false;
  if (action.action === "resolve_deposit") {
    const todo = a.todos.find(t => t.id === action.todoId && t.kind === "resolve_deposit");
    const choice = todo?.options.find(o => o.id === action.optionId);
    if (!choice) return false;
    entry.review.depositFen = choice.amountFen;
    entry.review.depositRef = choice.refs[0].text;
    entry.review.coverage = "complete";
    s.inputRev++;
    s.reconVersion = s.inputRev;
    s.rangeFen = choice.amountFen === 650000 ? [450000,530000] : [420000,500000];
    s.nextAction = "confirm";
    a.selectedOptionId = choice.id;
    a.selectedRefs = choice.refs;
    a.reasonCode = "confirm_calculation";
    a.todos = [{id:"confirm-2",kind:"confirm_calculation",message:"请核对本版扣款和参考区间。",
      blocks:["assemble","export"], options:[]}];
    if (s.handoff) {
      s.handoff.outdated = true;
      s.handoff.adoption = null;
      s.handoff.adoptedAt = null;
    }
    s.progressRev++;
  } else if (action.action === "request_handoff") {
    if (!s.handoff || s.handoff.status === "withdrawn" || s.handoff.outdated) {
      s.handoff = {id:"h-"+(s.progressRev+1),status:"queued",reasons:["user_request"],
        sourceInputRev:s.inputRev,createdAt:Math.floor(Date.now()/1000),shared:false,outdated:false,escalated:false};
    }
  } else if (action.action === "withdraw_handoff" && s.handoff?.id === action.handoffId &&
      s.handoff.status === "queued") {
    s.handoff.status = "withdrawn";
  } else if (action.action === "adopt_handoff") {
    const h = s.handoff;
    if (!h || h.id !== action.handoffId || h.status !== "answered" || h.outdated || h.adoption) return false;
    h.adoption = action.decision;
    h.adoptedAt = Math.floor(Date.now() / 1000);
  } else return false;
  s.progressRev++;
  return true;
}
