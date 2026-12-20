import { useState } from "react";
import { CheckCircle2, Handshake, MessageSquareText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { json, money, type Case, type Schema, type Workspace } from "./shared";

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

  return (
    <aside aria-label="案件助手" className="rounded-2xl border border-primary/15 bg-accent/60 p-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <span className="inline-flex items-center gap-1.5 text-[13px] font-semibold text-accent-foreground">
          <Handshake className="size-4" aria-hidden="true" />
          案件助手
        </span>
        <span role="status" className="text-xs leading-5 text-muted-foreground">
          内部复核（本机模拟）{handoff && " · " + stage[handoff.status] + " · " +
            handoff.reasons.map(r => reason[r]).join("、") + (handoff.outdated ? " · 基于旧版" : "")}
          {handoff?.escalated && " · 超时已标记"} · 未对外分享
        </span>
        <div className="ml-auto flex flex-wrap items-center gap-2">
          {canWithdraw && (
            <Button variant="outline" size="sm" className="h-8 rounded-full bg-card px-3 text-xs"
              onClick={() => submit({action:"withdraw_handoff",handoffId:handoff!.id})}>撤回复核</Button>
          )}
          {canRequest && (
            <Button variant="outline" size="sm" className="h-8 rounded-full bg-card px-3 text-xs"
              onClick={() => submit({action:"request_handoff"})}>申请人工复核</Button>
          )}
        </div>
      </div>

      {agent.todos.map(task => (
        <div key={task.id} className="mt-3 rounded-xl border border-border/70 bg-card p-3.5 text-sm">
          <p className="leading-6">{task.message}</p>
          {task.kind === "resolve_deposit" && (
            <fieldset className="mt-2.5 space-y-2">
              <legend className="text-xs text-muted-foreground">请选择已核实的金额</legend>
              {task.options.map(option => (
                <label key={option.id} className="flex items-start gap-2 rounded-lg border bg-card px-2.5 py-2 text-[13px] leading-6">
                  <input
                    className="mt-1.5 accent-[#1f6f5c]"
                    name="deposit-choice"
                    type="radio"
                    checked={selected === option.id}
                    onChange={() => choose(option.id)}
                  />
                  <span>
                    <b className="tabular-nums">{money(option.amountFen)}</b>
                    <span className="text-muted-foreground">　{option.refs.map(r => r.text).join(" / ")}</span>
                  </span>
                </label>
              ))}
              <label className="flex items-center gap-2 px-1 text-[13px] text-muted-foreground">
                <input
                  className="accent-[#1f6f5c]"
                  name="deposit-choice"
                  type="radio"
                  checked={selected === "later"}
                  onChange={() => choose("later")}
                />
                暂时无法确定，保留待办
              </label>
              <Button size="sm" className="h-9 rounded-lg px-3.5"
                disabled={!task.options.some(o => o.id === selected)}
                onClick={() => submit({action:"resolve_deposit",todoId:task.id,optionId:selected})}>
                确认金额并核算
              </Button>
            </fieldset>
          )}
        </div>
      ))}

      {handoff?.answer && (
        <div className="mt-3 rounded-xl border border-border/70 bg-card p-3.5">
          <p className="inline-flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
            <MessageSquareText className="size-3.5" aria-hidden="true" />
            顾问回填
          </p>
          <p className="mt-1.5 whitespace-pre-wrap break-words text-sm leading-7">{handoff.answer}</p>
          {handoff.adoption === "adopted" && (
            <p role="status" className="mt-2 inline-flex items-center gap-1.5 text-sm font-medium text-primary">
              <CheckCircle2 className="size-4" aria-hidden="true" />
              已采纳复核意见
            </p>
          )}
          {handoff.adoption === "declined" && (
            <p role="status" className="mt-2 text-sm font-medium text-muted-foreground">未采纳复核意见</p>
          )}
          {handoff.outdated && (
            <p className="mt-2 text-sm text-amber-900">基于旧版，复核意见已失效；请重新核对后再申请复核。</p>
          )}
          {canAdopt && (
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <Button size="sm" className="h-9 rounded-lg px-3.5"
                onClick={() => submit({ action: "adopt_handoff", handoffId: handoff.id, decision: "adopted" })}>
                采纳复核意见
              </Button>
              <Button variant="outline" size="sm" className="h-9 rounded-lg bg-card px-3.5"
                onClick={() => submit({ action: "adopt_handoff", handoffId: handoff.id, decision: "declined" })}>
                不采纳
              </Button>
            </div>
          )}
        </div>
      )}
    </aside>
  );
}
