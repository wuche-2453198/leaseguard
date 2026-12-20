import { useCallback, useEffect, useState } from "react";
import { Inbox, RefreshCw } from "lucide-react";
import AppHeader from "../AppHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { ApiError, json, type Case } from "../shared";

const REASONS: Record<string, string> = {
  user_request: "租客申请",
  dispute_over_limit: "争议金额超过 5,000 元",
  litigation: "诉讼",
  arbitration: "仲裁",
  low_confidence_high_risk: "高风险且抽取置信度低",
};

const STAGE: Record<string, string> = {
  pending: "待处理",
  queued: "排队中",
  accepted: "已接单",
  answered: "已回填",
  withdrawn: "已撤回",
};

const STAGE_TONE: Record<string, string> = {
  pending: "border-slate-200 bg-slate-50 text-slate-600",
  queued: "border-primary/20 bg-accent text-accent-foreground",
  accepted: "border-blue-200 bg-blue-50 text-blue-800",
  answered: "border-emerald-200 bg-emerald-50 text-emerald-800",
  withdrawn: "border-slate-200 bg-slate-50 text-slate-500",
};

export default function AdvisorWorkbench() {
  const [items, setItems] = useState<Case[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [drafts, setDrafts] = useState<Record<string, string>>({});

  const load = useCallback(async () => {
    try {
      setItems(await json<Case[]>("/advisor/handoffs"));
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "无法读取复核队列。");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function act(caseId: string, path: "accept" | "answer", body: unknown) {
    setBusy(true);
    setError("");
    try {
      const updated = await json<Case>("/cases/" + caseId + "/advisor/" + path, body);
      setItems(prev => prev.map(c => c.snapshot.caseId === caseId ? updated : c));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "操作失败，请刷新队列后重试。");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <AppHeader subtitle="人工复核 · 内部队列">
        <span className="hidden h-7 items-center rounded-full border bg-card px-3 text-xs text-muted-foreground sm:inline-flex">
          人工复核工作台 · 本机模拟
        </span>
        <a href="/" className="shrink-0 whitespace-nowrap text-muted-foreground underline-offset-4 hover:text-foreground hover:underline">
          ← 返回租客工作台
        </a>
      </AppHeader>

      <main className="mx-auto w-full max-w-[1120px] px-5 pb-16 pt-8 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight sm:text-[28px]">人工复核队列</h1>
            <p className="mt-1.5 text-sm text-muted-foreground">
              内部请求，未对外分享；本页无登录校验，仅用于本机演示。
            </p>
          </div>
          <div className="flex items-center gap-2.5">
            <Button
              variant="outline"
              className="h-9 rounded-xl bg-card px-3.5 text-[13px]"
              disabled={busy}
              onClick={() => { void load(); }}
            >
              <RefreshCw className="size-3.5" aria-hidden="true" />
              刷新队列
            </Button>
            <span className="text-xs text-muted-foreground">共 {items.length} 条</span>
          </div>
        </div>

        {error && (
          <div className="mt-4 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900" role="alert">
            {error}
          </div>
        )}

        {items.length === 0 ? (
          <div className="mt-8 flex flex-col items-center rounded-2xl border border-dashed bg-card/60 px-6 py-16 text-center">
            <span className="flex size-11 items-center justify-center rounded-2xl bg-accent text-accent-foreground">
              <Inbox className="size-5" aria-hidden="true" />
            </span>
            <p className="mt-3 text-sm font-medium">暂无人工复核任务</p>
            <p className="mt-1 text-sm text-muted-foreground">请先在租客工作台申请人工复核。</p>
          </div>
        ) : (
          <div className="mt-6 grid gap-4 xl:grid-cols-2">
            {items.map(c => {
              const s = c.snapshot;
              const h = s.handoff!;
              const draft = drafts[s.caseId] ?? "";
              const canAccept = (h.status === "queued" || h.status === "pending") && !h.outdated;
              const canAnswer = h.status === "accepted" && !h.outdated;
              const adoption = h.adoption === "adopted"
                ? "租客已采纳"
                : h.adoption === "declined"
                  ? "租客未采纳"
                  : "等待租客采纳";
              return (
                <Card key={s.caseId} className="rounded-2xl border-border/80">
                  <CardHeader>
                    <div className="flex flex-wrap items-center gap-2">
                      <CardTitle className="text-[16px] font-semibold">案件 #{s.caseId.slice(0, 8)}</CardTitle>
                      <Badge
                        variant="outline"
                        className={`h-5 rounded-full px-2 text-[11px] font-normal ${STAGE_TONE[h.status] ?? ""}`}
                      >
                        {STAGE[h.status] ?? h.status}
                      </Badge>
                      {h.outdated && (
                        <Badge variant="outline" className="h-5 rounded-full border-amber-300 bg-amber-50 px-2 text-[11px] font-normal text-amber-900">
                          基于旧版
                        </Badge>
                      )}
                      {h.escalated && (
                        <Badge variant="outline" className="h-5 rounded-full border-red-200 bg-red-50 px-2 text-[11px] font-normal text-red-800">
                          超时已标记
                        </Badge>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-3 text-sm">
                    <div className="grid gap-1.5 text-[12.5px] leading-5 text-muted-foreground">
                      <p>触发原因：{h.reasons.map(r => REASONS[r] ?? r).join("、")}</p>
                      <p>依据输入版本 v{h.sourceInputRev} · 当前 v{s.inputRev} · 存证 v{s.evidenceVersion}</p>
                    </div>
                    {h.outdated && (
                      <div className="rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-[13px] leading-6 text-amber-900">
                        输入依据已变化，本条意见失效；请等待租客重新申请复核。
                      </div>
                    )}
                    {h.answer && (
                      <div className="rounded-xl border bg-muted/40 p-3.5">
                        <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">顾问回填</p>
                        <p className="mt-1 whitespace-pre-wrap break-words text-[13.5px] leading-7">{h.answer}</p>
                        <p className="mt-2 text-[12px] text-muted-foreground">{adoption}</p>
                      </div>
                    )}
                    {canAccept && (
                      <Button
                        className="h-10 rounded-xl px-5"
                        disabled={busy}
                        onClick={() => {
                          void act(s.caseId, "accept", { requestId: crypto.randomUUID(), handoffId: h.id });
                        }}
                      >
                        接单
                      </Button>
                    )}
                    {canAnswer && (
                      <div className="space-y-2">
                        <label htmlFor={"answer-" + s.caseId} className="text-[13px] font-medium">
                          回填复核意见
                        </label>
                        <Textarea
                          id={"answer-" + s.caseId}
                          value={draft}
                          maxLength={2000}
                          className="min-h-24 rounded-xl bg-card leading-7"
                          placeholder="合成示例：建议先核对押金原句，再确认核算版本。"
                          onChange={e => setDrafts({ ...drafts, [s.caseId]: e.target.value })}
                        />
                        <Button
                          className="h-10 rounded-xl px-5"
                          disabled={busy || !draft.trim()}
                          onClick={() => {
                            const answer = draft.trim();
                            void act(s.caseId, "answer", {
                              requestId: crypto.randomUUID(),
                              handoffId: h.id,
                              answer,
                            }).then(() => setDrafts({ ...drafts, [s.caseId]: "" }));
                          }}
                        >
                          回填意见
                        </Button>
                      </div>
                    )}
                    {h.status === "answered" && !h.outdated && !h.adoption && (
                      <p className="text-[12.5px] text-muted-foreground">已回填，等待租客采纳。</p>
                    )}
                    {h.status === "withdrawn" && (
                      <p className="text-[12.5px] text-muted-foreground">租客已撤回复核申请。</p>
                    )}
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}

        <footer className="mt-14 border-t border-border/70 pt-5 text-xs leading-6 text-muted-foreground">
          租安 LeaseGuard · 人工复核工作台 · 本机合成数据，仅供演示。
        </footer>
      </main>
    </>
  );
}
