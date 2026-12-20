import { useCallback, useEffect, useState } from "react";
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
      <header>
        <div className="frame bar">
          <a href="/" className="brand">
            <svg viewBox="0 0 96 112" width="28" height="34" aria-hidden="true">
              <path fill="currentColor" fillRule="evenodd" d="M33 6H57V33Q57 40 64 40H76V61C76 77 65 89 48 103C31 89 20 77 20 61V19Q20 6 33 6Z M63 6L76 34H63Z M27 58L44 75L68 49L74 55L44 87L21 64Z"/>
            </svg>租安 <span>LeaseGuard</span>
          </a>
          <span className="mode">人工复核工作台 · 本机模拟</span>
          <a href="/">← 返回租客工作台</a>
        </div>
      </header>
      <main className="frame" style={{ paddingTop: 24 }}>
        <div className="bar title">
          <h1>人工复核队列</h1>
          <small>内部请求，未对外分享；本页无登录校验，仅用于本机演示。</small>
        </div>
        {error && <div className="error" role="alert">{error}</div>}
        <div className="bar" style={{ marginBottom: 16 }}>
          <Button variant="outline" className="h-10" disabled={busy} onClick={() => { void load(); }}>
            刷新队列
          </Button>
          <span className="text-sm text-muted-foreground">共 {items.length} 条</span>
        </div>
        {items.length === 0 ? (
          <p className="text-sm text-muted-foreground">暂无人工复核任务。请先在租客工作台申请人工复核。</p>
        ) : (
          <div className="space-y-4">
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
                <Card key={s.caseId}>
                  <CardHeader>
                    <div className="flex flex-wrap items-center gap-2">
                      <CardTitle>案件 #{s.caseId.slice(0, 8)}</CardTitle>
                      <Badge variant="outline">{STAGE[h.status] ?? h.status}</Badge>
                      {h.outdated && (
                        <Badge variant="outline" className="border-amber-200 bg-amber-50 text-amber-900">
                          基于旧版
                        </Badge>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-3 text-sm">
                    <p className="text-muted-foreground">
                      触发原因：{h.reasons.map(r => REASONS[r] ?? r).join("、")}
                    </p>
                    <p className="text-muted-foreground">
                      依据输入版本 v{h.sourceInputRev} · 当前 v{s.inputRev} · 存证 v{s.evidenceVersion}
                    </p>
                    {h.outdated && (
                      <p className="text-amber-900">
                        输入依据已变化，本条意见失效；请等待租客重新申请复核。
                      </p>
                    )}
                    {h.answer && (
                      <div className="rounded-md border bg-muted/40 p-3">
                        <p className="text-xs text-muted-foreground">顾问回填</p>
                        <p className="whitespace-pre-wrap break-words">{h.answer}</p>
                        <p className="mt-1 text-xs text-muted-foreground">{adoption}</p>
                      </div>
                    )}
                    {canAccept && (
                      <Button
                        className="h-11"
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
                        <label htmlFor={"answer-" + s.caseId} className="text-sm font-medium">
                          回填复核意见
                        </label>
                        <Textarea
                          id={"answer-" + s.caseId}
                          value={draft}
                          maxLength={2000}
                          className="min-h-24"
                          placeholder="合成示例：建议先核对押金原句，再确认核算版本。"
                          onChange={e => setDrafts({ ...drafts, [s.caseId]: e.target.value })}
                        />
                        <Button
                          className="h-11"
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
                      <p className="text-muted-foreground">已回填，等待租客采纳。</p>
                    )}
                    {h.status === "withdrawn" && (
                      <p className="text-muted-foreground">租客已撤回复核申请。</p>
                    )}
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
        <footer>租安 LeaseGuard · 人工复核工作台（本机合成数据，仅供演示）</footer>
      </main>
    </>
  );
}
