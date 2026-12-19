import type { Case } from "./shared";

const next = { recalculate: "待核算", confirm: "待确认", assemble: "可组装材料" };

export default function Progress({ current, url }: { current: Case; url: string }) {
  const s = current.snapshot;
  return <div className="bar status">
    <span title={s.caseId}>{current.source === "fixture" ? "样例" : "案件"} #{s.caseId.slice(0, 8)}</span>
    <span>存证 v{s.evidenceVersion} · {next[s.nextAction]}</span>
    <a href={url} target="_blank" rel="noreferrer">另开同案 ↗</a>
    <a href={url}>刷新案件</a>
    <a href="/">新建</a>
  </div>;
}
