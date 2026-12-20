/** UI-only replay of the shared fixture. Real decisions are made by the Python engine. */
import type { Case, Schema } from "./src/shared";

export function replay(entry: Case, action: Schema["AnswerQuestion"] | Schema["ResolveDeposit"] | Schema["RequestHandoff"] | Schema["WithdrawHandoff"]) {
  const s = entry.snapshot;
  const a = s.agent;
  if (!a || action.runId !== a.runId || action.expectedProgressRev !== s.progressRev ||
      action.inputRev !== s.inputRev) return false;
  if (action.action === "answer_question") {
    if (action.focus?.itemId!==a.itemPlan?.focus?.itemId || action.focus?.claimId!==a.itemPlan?.focus?.claimId) return false;
    const g=a.guidance;
    const question=g?.questions.find(q=>!q.answer);
    if (!g || g.status!=="asking" || g.sourceInputRev!==s.inputRev ||
        !question || question.id!==action.questionId || !["available","missing"].includes(action.answer)) return false;
    question.answer=action.answer;
    if (action.answer==="available" || g.questions.every(q=>q.answer)) {
      g.status=action.answer==="available" ? "available" : "unresolved";
      g.nextTip="模拟回答已保存，未更改核算依据。";
    }
  } else if (action.action === "resolve_deposit") {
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
    if (a.guidance) a.guidance.status = "outdated";
    a.selectedOptionId = choice.id;
    a.selectedRefs = choice.refs;
    a.reasonCode = "confirm_calculation";
    a.todos = [{id:"confirm-2",kind:"confirm_calculation",message:"请核对本版扣款和参考区间。",
      blocks:["assemble","export"], options:[]}];
    if (s.handoff) s.handoff.outdated = true;
    s.progressRev++;
  } else if (action.action === "request_handoff") {
    if (!s.handoff || s.handoff.status === "withdrawn") {
      s.handoff = {id:"h-"+(s.progressRev+1),status:"queued",reasons:["user_request"],
        sourceInputRev:s.inputRev,createdAt:Math.floor(Date.now()/1000),shared:false,outdated:false,escalated:false};
    }
  } else if (action.action === "withdraw_handoff" && s.handoff?.id === action.handoffId &&
      s.handoff.status === "queued") {
    s.handoff.status = "withdrawn";
  } else return false;
  s.progressRev++;
  return true;
}
