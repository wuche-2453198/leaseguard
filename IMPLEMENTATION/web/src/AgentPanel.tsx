import { useState } from "react";
import { json, money, type Case, type Schema, type Workspace } from "./shared";
import ItemPanel from "./ItemPanel";
import "./agent.css";

type Action = Schema["SelectFocus"] | Schema["AnswerQuestion"] | Schema["ResolveDeposit"] | Schema["RequestHandoff"] | Schema["WithdrawHandoff"];
type Intent = { action: "resolve_deposit"; todoId: string; optionId: string }
  | Pick<Schema["SelectFocus"],"action"|"focus">
  | Pick<Schema["AnswerQuestion"], "action" | "questionId" | "answer">
  | { action: "request_handoff" } | { action: "withdraw_handoff"; handoffId: string };
const reason = {
  user_request: "租客申请", dispute_over_limit: "争议金额超过 5,000 元",
  litigation: "诉讼", arbitration: "仲裁", low_confidence_high_risk: "高风险且抽取置信度低",
};
const stage = {pending: "待处理", queued: "排队中", accepted: "已接单", answered: "已回填", withdrawn: "已撤回"};

const gaps = {payment:"实付押金",version:"签署版本",wear:"自然损耗责任",condition:"入住状况",deduction:"扣款依据"};
const sources = {provider:"模型建议",rules:"规则建议",fallback:"模型不可用，已按规则处理",fixture:"固定样例"};
const tools = {deposit_refs:"核对押金出处",compare_versions:"比较版本",clause_refs:"定位条款",evidence_gaps:"检查存证",claim_support:"核对扣款支持材料"};

function Questions({ guide, submit }: {guide: Schema["Guidance"]; submit: (i:Intent)=>void}) {
  const current = guide.status === "asking" ? guide.questions.find(q => !q.answer) : null;
  if (guide.status === "outdated") return <p>核算依据已变更，前一版的追问已结束。</p>;
  return <section className="agent-guide" aria-label="材料核对" aria-live="polite">
    <small>{sources[guide.source]} · {tools[guide.tool]}</small>
    <h3>{gaps[guide.gap]}</h3>
    <p>{guide.finding}</p>
    {guide.questions.filter(q => q.answer).map(q => <p key={q.id}>
      {q.text} <b>{q.answer === "available" ? "能提供" : "暂时没有"}</b>
    </p>)}
    {current ? <>
      <strong>{current.text}</strong>
      <div className="agent-reply">
        <button onClick={() => submit({action:"answer_question",questionId:current.id,answer:"available"})}>能提供</button>
        <button className="soft" onClick={() => submit({action:"answer_question",questionId:current.id,answer:"missing"})}>暂时没有</button>
      </div>
      <small>可以稍后回答。回答仅记录材料线索，不会归档或改变金额。</small>
    </> : <p>{guide.nextTip}</p>}
  </section>;
}

export default function AgentPanel({ current, setCase, run }: Workspace) {
  const s = current.snapshot;
  const { agent, handoff } = s;
  const [selected, choose] = useState("");
  if (!agent) return null;

  function submit(intent: Intent) {
    if (!agent) return;
    const action = intent.action === "answer_question" ? {...intent, focus:agent.itemPlan?.focus} : intent;
    const command: Action = { ...action, requestId: crypto.randomUUID(), runId: agent.runId,
      expectedProgressRev: s.progressRev, inputRev: s.inputRev };
    run(async () => setCase(await json<Case>("/cases/" + s.caseId + "/agent/actions", command)));
  }

  return <aside className="agent-panel" aria-label="案件助手">
    <strong>案件助手</strong>
    {agent.steps.includes("provider_model") && <p>{agent.steps.includes("planner_fallback") ?
      "服务商模型未返回有效选择，已按默认顺序展示。" : "服务商模型仅调整待办顺序，金额仍需你确认。"}</p>}
    {agent.steps.includes("guidance_skipped_budget") && <p>本次审查的剩余步骤已留给核算和复核，未额外追问。</p>}
    <ItemPanel workspace={{current, setCase, run}} select={focus=>submit({action:"select_focus",focus})}/>
    {agent.guidance && <Questions guide={agent.guidance} submit={submit}/>}
    {!agent.guidance && agent.steps.includes("guidance_fallback") && <p>模型暂未给出可用建议，原有待办仍可继续。</p>}
    {!agent.guidance && agent.steps.includes("keyword_priority") && <p>已按诉求关键词排列待办。</p>}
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
          {current.inventory?.length === 0 ? "确认合同金额" : "确认金额并核算"}
        </button>
      </fieldset>}
    </div>)}
    <div className="agent-queue">
      <span role="status">内部复核（本机模拟）{handoff && " · " + stage[handoff.status] + " · " +
        handoff.reasons.map(r => reason[r]).join("、") + (handoff.outdated ? " · 基于旧版" : "")}
        {handoff?.escalated && " · 超时已标记"} · 合同和存证未对外分享</span>
      {(!handoff || handoff.status === "withdrawn") ?
        <button className="soft" onClick={() => submit({action:"request_handoff"})}>申请人工复核</button> :
        ["queued","pending"].includes(handoff.status) &&
        <button className="soft" onClick={() => submit({action:"withdraw_handoff",handoffId:handoff.id})}>撤回复核</button>}
    </div>
  </aside>;
}
