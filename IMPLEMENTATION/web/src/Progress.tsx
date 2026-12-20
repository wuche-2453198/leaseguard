import { ArrowUpRight, Plus, RefreshCw } from "lucide-react";
import type { Case } from "./shared";

const next = { recalculate: "待核算", confirm: "待确认", assemble: "可组装材料" };
const width = { recalculate: 34, confirm: 67, assemble: 100 };

export default function Progress({ current, url }: { current: Case; url: string }) {
  const s = current.snapshot;
  return (
    <div className="sb-case">
      <div className="sb-case-top">
        <span className="dot" />
        <span title={s.caseId}>{current.source === "fixture" ? "样例" : "案件"} #{s.caseId.slice(0, 8)}</span>
      </div>
      <small>存证 v{s.evidenceVersion} · {next[s.nextAction]}</small>
      <div className="sb-case-bar" aria-hidden="true">
        <i style={{ width: width[s.nextAction] + "%" }} />
      </div>
      <div className="sb-case-links">
        <a href={url} target="_blank" rel="noreferrer">
          另开同案 <ArrowUpRight className="size-3" aria-hidden="true" />
        </a>
        <a href={url}>
          <RefreshCw className="size-3" aria-hidden="true" />
          刷新案件
        </a>
        <a href="/">
          <Plus className="size-3" aria-hidden="true" />
          新建
        </a>
      </div>
    </div>
  );
}
