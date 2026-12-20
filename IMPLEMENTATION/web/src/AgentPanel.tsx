import { useState } from "react";
import { json, money, type Case, type Schema, type Workspace } from "./shared";
import "./agent.css";

type Action = Schema["ResolveDeposit"] | Schema["RequestHandoff"] | Schema["WithdrawHandoff"] | Schema["AdoptHandoff"];
type Intent = { action: "resolve_deposit"; todoId: string; optionId: string }
  | { action: "request_handoff" } | { action: "withdraw_handoff"; handoffId: string }
  | { action: "adopt_handoff"; handoffId: string; decision: "adopted" | "declined" };
const reason = {
  user_request: "租客申请", dispute_over_limit: "争议金额超过 5,000 元",
  litigation: "诉讼", arbitration: "仲裁", low_confidence_high_risk: "高风险且抽取置信度低",
};
const stage = {pending: "待处理", queued: "排队中", accepted: "已接单", answered: "已回填", withdrawn: "已撤回"};

export default function AgentPanel({ current, setCase, run }: Workspace) {
  const s = current.snapshot;
  const { agent, handoff } = s;
  const [selected, choose] = useState("");
  if (!agent) return null;

  function submit(intent: Intent) {
    if (!agent) return;
    const command: Action = { ...intent, requestId: crypto.randomUUID(), runId: agent.runId,
      expectedProgressRev: s.progressRev, inputRev: s.inputRev };
    run(async () => setCase(await json<Case>("/cases/" + s.caseId + "/agent/actions", command)));
  }

  const canWithdraw = !!handoff && (handoff.status === "pending" || handoff.status === "queued") && !handoff.outdated;
  const canRequest = !handoff || handoff.status === "withdrawn" || handoff.outdated;
  const canAdopt = !!handoff && handoff.status === "answered" && !handoff.outdated && !handoff.adoption;

  return <aside className="agent-panel" aria-label="案件助手">
    <strong>案件助手</strong>
    {agent.todos.map(task => <div key={task.id}>
      <div>{task.message}</div>
      {task.kind === "resolve_deposit" && <fieldset>
        <legend>请选择已核实的金额</legend>
        {task.options.map(option => <label key={option.id}>
          <input name="deposit-choice" type="radio" checked={selected === option.id}
            onChange={() => choose(option.id)}/>
          <b>{money(option.amountFen)}</b>　{option.refs.map(r => r.text).join(" / ")}
        </label>)}
        <label><input name="deposit-choice" type="radio" checked={selected === "later"}
          onChange={() => choose("later")}/>暂时无法确定，保留待办</label>
        <button disabled={!task.options.some(o => o.id === selected)}
          onClick={() => submit({action:"resolve_deposit",todoId:task.id,optionId:selected})}>
          确认金额并核算
        </button>
      </fieldset>}
    </div>)}
    <div className="agent-queue">
      <span role="status">内部复核（本机模拟）{handoff && " · " + stage[handoff.status] + " · " +
        handoff.reasons.map(r => reason[r]).join("、") + (handoff.outdated ? " · 基于旧版" : "")}
        {handoff?.escalated && " · 超时已标记"} · 未对外分享</span>
      {canWithdraw && <button className="soft" onClick={() => submit({action:"withdraw_handoff",handoffId:handoff!.id})}>撤回复核</button>}
      {canRequest && <button className="soft" onClick={() => submit({action:"request_handoff"})}>申请人工复核</button>}
    </div>
    {handoff?.answer && (
      <div className="agent-answer">
        <strong>顾问回填</strong>
        <p className="whitespace-pre-wrap break-words">{handoff.answer}</p>
        {handoff.adoption === "adopted" && <p role="status" className="text-sm">已采纳复核意见</p>}
        {handoff.adoption === "declined" && <p role="status" className="text-sm">未采纳复核意见</p>}
        {handoff.outdated && (
          <p className="text-sm">基于旧版，复核意见已失效；请重新核对后再申请复核。</p>
        )}
        {canAdopt && (
          <div className="agent-decide">
            <button className="soft" onClick={() => submit({ action: "adopt_handoff", handoffId: handoff.id, decision: "adopted" })}>
              采纳复核意见
            </button>
            <button className="soft" onClick={() => submit({ action: "adopt_handoff", handoffId: handoff.id, decision: "declined" })}>
              不采纳
            </button>
          </div>
        )}
      </div>
    )}
  </aside>;
}
