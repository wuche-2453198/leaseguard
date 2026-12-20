import { useState } from "react";
import { AlertTriangle, Camera, CheckCircle2, ReceiptText } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Separator } from "@/components/ui/separator";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { json, money, type Case, type Schema, type Workspace } from "../shared";

const SUPPORT = {
  full: {
    label: "支持",
    hit: "计入上限",
    tone: "border-emerald-200 bg-emerald-50 text-emerald-800",
  },
  partial: {
    label: "部分支持",
    hit: "计入下限",
    tone: "border-amber-200 bg-amber-50 text-amber-900",
  },
  insufficient: {
    label: "暂不计扣",
    hit: "不计入",
    tone: "border-slate-200 bg-slate-50 text-slate-600",
  },
} as const;

export default function Ledger({ current, run, setCase }: Workspace) {
  const { review, snapshot: s, claims } = current;
  const { inputRev, reconVersion } = s;
  const [checked, setChecked] = useState(false);
  const [requestId] = useState(() => crypto.randomUUID());
  type Calls = { "/calculate": Schema["Version"]; "/confirm": Schema["Reference"]; "/evidence": Schema["Archive"] };
  function update<P extends keyof Calls>(path: P, params: Calls[P]) {
    run(async () => setCase(await json<Case>("/cases/" + s.caseId + path, params)));
  }

  const sumOf = (support: string) => claims.filter(c => c.support === support).reduce((n, c) => n + c.amountFen, 0);
  const fullSum = sumOf("full");
  const partialSum = sumOf("partial");
  const skipped = claims.filter(c => c.support === "insufficient");
  const deposit = review.depositFen;
  const upper = deposit === null ? null : Math.max(0, deposit - fullSum);
  const lower = upper === null ? null : Math.max(0, upper - partialSum);
  const agentBlocks = s.agent?.todos.some(t => t.blocks.includes("calculate")) ?? false;
  const canCalculate = deposit !== null && s.agent?.status !== "reconciling" && !agentBlocks;

  return (
    <div className="grid gap-4 lg:grid-cols-[1.08fr_1fr] lg:items-start">
      {/* 左：扣款与区间 */}
      <Card className="rounded-2xl border-border/80">
        <CardHeader>
          <div className="flex items-center gap-2.5">
            <span className="flex size-9 items-center justify-center rounded-xl bg-accent text-accent-foreground">
              <ReceiptText className="size-4.5" aria-hidden="true" />
            </span>
            <div>
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.14em] text-muted-foreground">02 / 押金核算</p>
              <CardTitle className="mt-0.5 text-[17px] font-semibold tracking-tight">逐项核对扣款</CardTitle>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-3 rounded-xl border bg-card p-3.5">
            <div className="min-w-0 flex-1">
              <p className="text-[13px] text-muted-foreground">合同押金</p>
              <blockquote className="mt-2 break-words rounded-xl border-l-[3px] border-primary/70 bg-muted/60 px-3.5 py-2.5 text-sm leading-7">
                {review.depositRef ?? "未获取明确押金，请先补充合同文本。"}
              </blockquote>
              <p className="mt-2 text-xs text-muted-foreground">
                当前证据：
                {s.evidenceRefs.length
                  ? s.evidenceRefs.join("、")
                  : s.gaps.length
                    ? "缺少 " + s.gaps.join("、")
                    : "无"}
              </p>
            </div>
            <span className="text-[26px] font-semibold tabular-nums tracking-tight">
              {deposit === null ? "待补充" : money(deposit)}
            </span>
          </div>

          <div className="overflow-hidden rounded-xl border">
            <Table>
              <TableHeader>
                <TableRow className="bg-muted/50 hover:bg-muted/50">
                  <TableHead className="h-9 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">主张</TableHead>
                  <TableHead className="h-9 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">金额</TableHead>
                  <TableHead className="h-9 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">人工判断</TableHead>
                  <TableHead className="h-9 text-right text-[11px] font-medium uppercase tracking-wider text-muted-foreground">是否扣减</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {claims.map(c => (
                  <TableRow key={c.name} className="hover:bg-muted/30">
                    <TableCell className="py-2.5 text-[13.5px] font-medium">{c.name}</TableCell>
                    <TableCell className="py-2.5 text-[13.5px] tabular-nums">{money(c.amountFen)}</TableCell>
                    <TableCell className="py-2.5">
                      <Badge variant="outline" className={`h-5 rounded-full px-2 text-[11px] font-normal ${SUPPORT[c.support].tone}`}>
                        {SUPPORT[c.support].label}
                      </Badge>
                    </TableCell>
                    <TableCell className="py-2.5 text-right text-[12.5px] text-muted-foreground">{SUPPORT[c.support].hit}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>

          <div className="space-y-2 rounded-xl border bg-muted/30 p-3.5 text-[13px] leading-6">
            <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">计算明细</p>
            <p className="text-muted-foreground">上限 = 押金 − 全额支持的金额；下限 = 上限 − 部分支持的金额。</p>
            {deposit !== null && upper !== null && lower !== null && (
              <>
                <Separator />
                <p className="tabular-nums">上限 = {money(deposit)} − {money(fullSum)} = {money(upper)}</p>
                <p className="tabular-nums">下限 = {money(upper)} − {money(partialSum)} = {money(lower)}</p>
              </>
            )}
            {skipped.length > 0 && (
              <p className="text-xs leading-5 text-muted-foreground">
                暂不计扣项（{skipped.map(c => c.name).join("、")}）：
                {s.gaps.length ? "缺少" + s.gaps.join("、") + "，" : "证据不足，"}
                本次不扣减，上下限不变。
              </p>
            )}
          </div>

          {s.rangeFen && (
            <div className="rounded-xl border border-primary/20 bg-accent/60 p-4">
              <h3 className="text-[11px] font-medium uppercase tracking-wider text-accent-foreground/80">
                参考返还区间 · v{reconVersion}
              </h3>
              <div className="mt-1 text-[30px] font-semibold tracking-tight tabular-nums">
                {s.rangeFen.map(money).join(" – ")}
              </div>
              {deposit !== null && deposit > 0 && (() => {
                const [low, high] = s.rangeFen;
                const lowPct = Math.min(100, (low / deposit) * 100);
                const highPct = Math.min(100, (high / deposit) * 100);
                return (
                  <div className="mt-3" aria-hidden="true">
                    <div className="relative h-2 w-full rounded-full bg-white/80">
                      <div
                        className="absolute inset-y-0 rounded-full bg-primary/70"
                        style={{ left: `${lowPct}%`, width: `${Math.max(highPct - lowPct, 1.5)}%` }}
                      />
                    </div>
                    <div className="mt-1.5 flex justify-between text-[11px] tabular-nums text-accent-foreground/80">
                      <span>下限 {money(low)}</span>
                      <span>上限 {money(high)}</span>
                    </div>
                  </div>
                );
              })()}
            </div>
          )}

          {reconVersion === null ? (
            <div className="flex flex-wrap items-center gap-2">
              <Button
                className="h-11 rounded-xl px-5"
                disabled={!canCalculate}
                onClick={() => update("/calculate", { inputRev })}
              >
                {inputRev === 1 ? "计算返还区间" : "按新存证重新核算"}
              </Button>
              {agentBlocks && (
                <span className="text-xs text-muted-foreground">有 Agent 待办阻塞，先完成待办或申请人工复核。</span>
              )}
            </div>
          ) : s.confirmedVersion === null ? (
            <Button
              className="h-11 rounded-xl px-5"
              onClick={() => update("/confirm", { inputRev, reconVersion })}
            >
              确认核算 v{reconVersion}
            </Button>
          ) : (
            <strong className="inline-flex items-center gap-1.5 text-sm font-medium text-primary">
              <CheckCircle2 className="size-4" aria-hidden="true" />
              已确认核算 v{reconVersion}
            </strong>
          )}
        </CardContent>
      </Card>

      {/* 右：补证与对照 */}
      <Card className="rounded-2xl border-border/80">
        <CardHeader>
          <div className="flex items-center gap-2.5">
            <span className="flex size-9 items-center justify-center rounded-xl bg-accent text-accent-foreground">
              <Camera className="size-4.5" aria-hidden="true" />
            </span>
            <div>
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.14em] text-muted-foreground">补充存证 / 入住对照</p>
              <CardTitle className="mt-0.5 text-[17px] font-semibold tracking-tight">
                {s.evidenceRefs.length ? "入住旧照已归档" : "地板划痕缺少对照"}
              </CardTitle>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <img
            className="h-44 w-full rounded-xl border bg-muted object-contain"
            src="/api/v1/sample-photo"
            alt="合成入住旧照中的地板"
          />
          {s.evidenceRefs.length ? (
            <>
              <p className="text-sm">
                {s.evidenceRefs.join("、")} · 存证 v{s.evidenceVersion}
              </p>
              <Alert className="rounded-xl border-amber-300 bg-amber-50 text-amber-900">
                <AlertTriangle className="size-4" aria-hidden="true" />
                <AlertTitle>补证后旧确认已失效</AlertTitle>
                <AlertDescription>
                  即使金额相同，也需要按新存证重算并确认新版。旧核算与旧材料不能再下载。
                </AlertDescription>
              </Alert>
              {s.nextAction === "recalculate" && (
                <p className="text-sm text-muted-foreground">下一步：在左侧点击重新核算按钮。</p>
              )}
              {s.nextAction === "confirm" && reconVersion !== null && (
                <p className="text-sm text-muted-foreground">下一步：核对新版区间后，在左侧确认新版。</p>
              )}
            </>
          ) : (
            <>
              <p className="text-sm leading-6 text-muted-foreground">归档后，旧核算和材料立即失效。请先完成首版核算。</p>
              <label className="flex items-start gap-2.5 rounded-xl border bg-card p-3 text-sm leading-6">
                <Checkbox
                  className="mt-0.5"
                  checked={checked}
                  onCheckedChange={v => setChecked(v === true)}
                />
                已核对样例来源，确认入住时已有划痕
              </label>
              <Button
                variant="outline"
                className="h-11 rounded-xl bg-card px-5"
                disabled={!checked || !reconVersion}
                onClick={() => update("/evidence", { inputRev, requestId, sourceChecked: checked })}
              >
                归档入住旧照
              </Button>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
