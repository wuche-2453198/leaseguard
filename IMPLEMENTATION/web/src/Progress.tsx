import { ArrowUpRight, Plus, RefreshCw } from "lucide-react";
import type { Case } from "./shared";

const next = { recalculate: "待核算", confirm: "待确认", assemble: "可组装材料" };

export default function Progress({ current, url }: { current: Case; url: string }) {
  const s = current.snapshot;
  return (
    <div className="flex flex-wrap items-center gap-x-2.5 gap-y-2 rounded-2xl border bg-card/70 px-3.5 py-2.5 text-sm">
      <span
        title={s.caseId}
        className="inline-flex h-6 items-center rounded-full bg-secondary px-2.5 text-xs font-medium text-secondary-foreground"
      >
        {current.source === "fixture" ? "样例" : "案件"} #{s.caseId.slice(0, 8)}
      </span>
      <span className="text-muted-foreground">存证 v{s.evidenceVersion}</span>
      <span className="text-muted-foreground/60" aria-hidden="true">/</span>
      <span className="font-medium">{next[s.nextAction]}</span>
      <span className="ml-auto flex flex-wrap items-center gap-x-3 gap-y-1 text-xs sm:text-sm">
        <a
          className="inline-flex items-center gap-1 text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
          href={url}
          target="_blank"
          rel="noreferrer"
        >
          另开同案 <ArrowUpRight className="size-3.5" aria-hidden="true" />
        </a>
        <a
          className="inline-flex items-center gap-1 text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
          href={url}
        >
          <RefreshCw className="size-3.5" aria-hidden="true" />
          刷新案件
        </a>
        <a
          className="inline-flex items-center gap-1 text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
          href="/"
        >
          <Plus className="size-3.5" aria-hidden="true" />
          新建
        </a>
      </span>
    </div>
  );
}
