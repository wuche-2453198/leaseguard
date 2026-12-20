import { useState, type ReactNode } from "react";
import { AlertTriangle, CheckCircle2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Separator } from "@/components/ui/separator";
import { json, money, type Case, type Schema, type Workspace } from "../shared";

const SUPPORT = {
  full: { label: "支持", hit: "计入上限", tone: "border-emerald-200 bg-emerald-50 text-emerald-800" },
  partial: { label: "部分支持", hit: "计入下限", tone: "border-amber-200 bg-amber-50 text-amber-900" },
  insufficient: { label: "暂不计扣", hit: "不计入", tone: "border-border bg-muted text-muted-foreground" },
} as const;

export default function Ledger({ current, run, setCase, agent }: Workspace & { agent?: ReactNode }) {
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
    <div className="view">
      {/* 左：扣款核对 */}
      <main className="doc-col">
        <div className="doc-head">
          <div className="l"><b>押金核算</b><span>逐项核对扣款</span></div>
          <div className="tool" aria-hidden="true"><span className="on">扣款明细</span><span>参考区间</span></div>
        </div>

        <div className="paper-card">
          <h3>扣款核对 <span className="k">DEPOSIT</span></h3>

          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="min-w-0 flex-1">
              <p className="text-[12.5px] text-muted-foreground">合同押金</p>
              <div className="qbox" style={{ marginTop: 8 }}>
                <div>{review.depositRef ?? "未获取明确押金，请先补充合同文本。"}</div>
              </div>
              <p className="mt-2 text-[11px] text-muted-foreground">
                当前证据：{s.evidenceRefs.length ? s.evidenceRefs.join("、") : s.gaps.length ? "缺少 " + s.gaps.join("、") : "无"}
              </p>
            </div>
            <span className="text-[26px] font-semibold tabular-nums tracking-tight">
              {deposit === null ? "待补充" : money(deposit)}
            </span>
          </div>

          <div className="mt-4 overflow-hidden rounded-xl border border-border">
            <table className="w-full border-collapse text-[12.5px]">
              <thead>
                <tr className="bg-muted/50">
                  <th className="px-2 py-2 text-left text-[10.5px] font-medium uppercase tracking-[0.08em] text-muted-foreground">主张</th>
                  <th className="px-2 py-2 text-right text-[10.5px] font-medium uppercase tracking-[0.08em] text-muted-foreground">金额</th>
                  <th className="px-2 py-2 text-left text-[10.5px] font-medium uppercase tracking-[0.08em] text-muted-foreground">人工判断</th>
                  <th className="px-2 py-2 text-right text-[10.5px] font-medium uppercase tracking-[0.08em] text-muted-foreground">是否扣减</th>
                </tr>
              </thead>
              <tbody>
                {claims.map(c => (
                  <tr key={c.name} className="border-t border-border">
                    <td className="px-2 py-2.5 font-medium">{c.name}</td>
                    <td className="px-2 py-2.5 text-right tabular-nums">{money(c.amountFen)}</td>
                    <td className="px-2 py-2.5">
                      <Badge variant="outline" className={`h-5 rounded-full px-2 text-[10.5px] font-normal ${SUPPORT[c.support].tone}`}>
                        {SUPPORT[c.support].label}
                      </Badge>
                    </td>
                    <td className="px-2 py-2.5 text-right text-[11.5px] text-muted-foreground">{SUPPORT[c.support].hit}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="calc">
            <p>上限 = 押金 − 全额支持的金额；下限 = 上限 − 部分支持的金额。</p>
            {deposit !== null && upper !== null && lower !== null && (
              <>
                <Separator className="my-2 bg-border" />
                <p className="tabular-nums">上限 = {money(deposit)} − {money(fullSum)} = {money(upper)}</p>
                <p className="tabular-nums">下限 = {money(upper)} − {money(partialSum)} = {money(lower)}</p>
              </>
            )}
            {skipped.length > 0 && (
              <p className="text-[11.5px] leading-5">
                暂不计扣项（{skipped.map(c => c.name).join("、")}）：
                {s.gaps.length ? "缺少" + s.gaps.join("、") + "，" : "证据不足，"}
                本次不扣减，上下限不变。
              </p>
            )}
          </div>

          {s.rangeFen && (
            <div className="range">
              <small>参考返还区间 · v{reconVersion}</small>
              <b>{s.rangeFen.map(money).join(" – ")}</b>
              {deposit !== null && deposit > 0 && (() => {
                const [low, high] = s.rangeFen;
                const lowPct = Math.min(100, (low / deposit) * 100);
                const highPct = Math.min(100, (high / deposit) * 100);
                return (
                  <div aria-hidden="true">
                    <div className="bar">
                      <i style={{ left: `${lowPct}%`, width: `${Math.max(highPct - lowPct, 1.5)}%` }} />
                    </div>
                    <div className="ends tabular-nums">
                      <span>下限 {money(low)}</span>
                      <span>上限 {money(high)}</span>
                    </div>
                  </div>
                );
              })()}
            </div>
          )}

          {reconVersion === null ? (
            <div className="mt-4 flex flex-wrap items-center gap-2">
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
            <div className="mt-4">
              <Button
                className="h-11 rounded-xl px-5"
                onClick={() => update("/confirm", { inputRev, reconVersion })}
              >
                确认核算 v{reconVersion}
              </Button>
            </div>
          ) : (
            <div className="mt-4">
              <strong className="inline-flex items-center gap-1.5 text-sm font-medium text-primary">
                <CheckCircle2 className="size-4" aria-hidden="true" />
                已确认核算 v{reconVersion}
              </strong>
            </div>
          )}
        </div>
      </main>

      {/* 右：补充存证 */}
      <aside className="side">
        {agent}
        <div className="side-title"><b>补充存证</b><span>入住对照</span></div>
        <section className="review">
          <div className="rev-head">
            <span className="flag" style={{ background: s.evidenceRefs.length ? "var(--lg-green)" : "var(--lg-warn)" }} />
            {s.evidenceRefs.length ? "入住旧照已归档" : "地板划痕缺少对照"}
            <span className="rv">存证 v{s.evidenceVersion}</span>
          </div>
          <div className="rev-body">
            <div className="photo-card">
              <img src="/api/v1/sample-photo" alt="合成入住旧照中的地板划痕" />
              <div className="cap">合成样例照片（系统自带，非真实证据）</div>
            </div>

            {s.evidenceRefs.length ? (
              <>
                <p className="mt-2 text-[12.5px]">{s.evidenceRefs.join("、")} · 存证 v{s.evidenceVersion}</p>
                <div className="mt-3 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2.5 text-[12px] leading-6 text-amber-900">
                  <b className="flex items-center gap-1.5 text-[12.5px]">
                    <AlertTriangle className="size-3.5" aria-hidden="true" />补证后旧确认已失效
                  </b>
                  <p className="mt-0.5">即使金额相同，也需要按新存证重算并确认新版。旧核算与旧材料不能再下载。</p>
                </div>
                {s.nextAction === "recalculate" && (
                  <p className="mt-2 text-[12px] text-muted-foreground">下一步：在左侧点击重新核算按钮。</p>
                )}
                {s.nextAction === "confirm" && reconVersion !== null && (
                  <p className="mt-2 text-[12px] text-muted-foreground">下一步：核对新版区间后，在左侧确认新版。</p>
                )}
              </>
            ) : (
              <>
                <p className="mt-2 text-[12px] leading-6 text-muted-foreground">归档后，旧核算和材料立即失效。请先完成首版核算。</p>
                <label className="mt-2 flex items-start gap-2.5 rounded-lg border border-border bg-[#fdfbf6] px-3 py-2.5 text-[12px] leading-6">
                  <Checkbox className="mt-0.5" checked={checked} onCheckedChange={v => setChecked(v === true)} />
                  已核对样例来源，确认入住时已有划痕
                </label>
                <div className="mt-2">
                  <Button
                    variant="outline"
                    className="h-10 w-full rounded-lg bg-card px-4"
                    disabled={!checked || !reconVersion}
                    onClick={() => update("/evidence", { inputRev, requestId, sourceChecked: checked })}
                  >
                    归档入住旧照
                  </Button>
                </div>
              </>
            )}
          </div>
        </section>
      </aside>
    </div>
  );
}
