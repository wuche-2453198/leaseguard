import { useState } from "react";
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
    tone: "border-slate-200 bg-slate-50 text-slate-700",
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
    <div className="grid gap-4 lg:grid-cols-[1.1fr_1fr] lg:items-start">
      {/* 左：扣款与区间 */}
      <Card>
        <CardHeader>
          <p className="font-mono text-xs tracking-wide text-muted-foreground">02 / 押金核算</p>
          <CardTitle>逐项核对扣款</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="rounded-lg border p-3">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <span className="text-sm text-muted-foreground">合同押金</span>
              <span className="text-2xl font-semibold tabular-nums">
                {deposit === null ? "待补充" : money(deposit)}
              </span>
            </div>
            <blockquote className="mt-2 break-words rounded-md border-l-2 border-primary bg-muted/60 px-3 py-2 text-sm leading-6">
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

          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>主张</TableHead>
                <TableHead>金额</TableHead>
                <TableHead>人工判断</TableHead>
                <TableHead>是否扣减</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {claims.map(c => (
                <TableRow key={c.name}>
                  <TableCell>{c.name}</TableCell>
                  <TableCell className="tabular-nums">{money(c.amountFen)}</TableCell>
                  <TableCell>
                    <Badge variant="outline" className={SUPPORT[c.support].tone}>
                      {SUPPORT[c.support].label}
                    </Badge>
                  </TableCell>
                  <TableCell>{SUPPORT[c.support].hit}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>

          <div className="space-y-2 rounded-lg border p-3 text-sm">
            <p className="font-medium">计算明细</p>
            <p className="text-muted-foreground">上限 = 押金 − 全额支持的金额；下限 = 上限 − 部分支持的金额。</p>
            {deposit !== null && upper !== null && lower !== null && (
              <>
                <Separator />
                <p className="tabular-nums">上限 = {money(deposit)} − {money(fullSum)} = {money(upper)}</p>
                <p className="tabular-nums">下限 = {money(upper)} − {money(partialSum)} = {money(lower)}</p>
              </>
            )}
            {skipped.length > 0 && (
              <p className="text-xs text-muted-foreground">
                暂不计扣项（{skipped.map(c => c.name).join("、")}）：
                {s.gaps.length ? "缺少" + s.gaps.join("、") + "，" : "证据不足，"}
                本次不扣减，上下限不变。
              </p>
            )}
          </div>

          {s.rangeFen && (
            <div>
              <h3 className="text-sm font-medium">参考返还区间 · v{reconVersion}</h3>
              <div className="text-3xl font-semibold tabular-nums">{s.rangeFen.map(money).join(" – ")}</div>
            </div>
          )}

          {reconVersion === null ? (
            <div className="flex flex-wrap items-center gap-2">
              <Button
                className="h-11 px-5"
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
              className="h-11 px-5"
              onClick={() => update("/confirm", { inputRev, reconVersion })}
            >
              确认核算 v{reconVersion}
            </Button>
          ) : (
            <strong className="clear text-sm">已确认核算 v{reconVersion}</strong>
          )}
        </CardContent>
      </Card>

      {/* 右：补证与对照 */}
      <Card>
        <CardHeader>
          <p className="font-mono text-xs tracking-wide text-muted-foreground">补充存证 / 入住对照</p>
          <CardTitle>{s.evidenceRefs.length ? "入住旧照已归档" : "地板划痕缺少对照"}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <img
            className="h-40 w-full rounded-md border bg-muted object-contain"
            src="/api/v1/sample-photo"
            alt="合成入住旧照中的地板"
          />
          {s.evidenceRefs.length ? (
            <>
              <p className="text-sm">
                {s.evidenceRefs.join("、")} · 存证 v{s.evidenceVersion}
              </p>
              <Alert className="border-amber-300 bg-amber-50 text-amber-900">
                <AlertTitle>补证后旧确认已失效</AlertTitle>
                <AlertDescription>
                  即使金额相同，也需要按新存证重算并确认新版。旧核算与旧材料不能再下载。
                </AlertDescription>
              </Alert>
              {s.nextAction === "recalculate" && (
                <p className="text-sm">下一步：在左侧点击重新核算按钮。</p>
              )}
              {s.nextAction === "confirm" && reconVersion !== null && (
                <p className="text-sm">下一步：核对新版区间后，在左侧确认新版。</p>
              )}
            </>
          ) : (
            <>
              <p className="text-sm text-muted-foreground">归档后，旧核算和材料立即失效。请先完成首版核算。</p>
              <label className="flex items-center gap-2 text-sm">
                <Checkbox
                  checked={checked}
                  onCheckedChange={v => setChecked(v === true)}
                />
                已核对样例来源，确认入住时已有划痕
              </label>
              <Button
                variant="outline"
                className="h-11"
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
