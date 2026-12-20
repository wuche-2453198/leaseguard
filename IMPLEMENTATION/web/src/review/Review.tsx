import type { CSSProperties, ReactNode } from "react";
import { AlertTriangle, ArrowLeft, CheckCircle2, CircleHelp } from "lucide-react";
import { Button } from "@/components/ui/button";
import { examples, json, money, type Case, type Info, type Schema, type Task } from "../shared";

type Props = {
  text: string;
  setText: (text: string) => void;
  info: Info;
  run: Task;
  current?: Case;
  setCase: (value: Case) => void;
  agent?: ReactNode;
};

const RISK = {
  hit: {
    label: "命中赔偿风险",
    meaning: "合同把自然损耗的修复责任写在了租客（乙方）身上。签约前可以争取改为「正常损耗由出租人承担」。",
    box: {} as CSSProperties,
    title: {} as CSSProperties,
    flag: "var(--lg-danger)",
    Icon: AlertTriangle,
  },
  clear: {
    label: "未命中本条规则",
    meaning: "合同明确写了自然损耗不由租客赔偿。这不代表合同其他条款都没有风险。",
    box: { borderLeftColor: "var(--lg-green)", background: "var(--lg-green-soft)", color: "#1f4438" },
    title: { color: "#1f4438" },
    flag: "var(--lg-green)",
    Icon: CheckCircle2,
  },
  review: {
    label: "责任需人工复核",
    meaning: "条款表述不明确（例如「双方另行协商」），系统没有判定它构成风险。待复核不等于没有风险，请人工确认。",
    box: { borderLeftColor: "var(--lg-warn)", background: "var(--lg-warn-soft)", color: "#6b4a12" },
    title: { color: "#6b4a12" },
    flag: "var(--lg-warn)",
    Icon: CircleHelp,
  },
} as const;

export default function Review({ text, setText, info, run, current, setCase, agent }: Props) {
  const r = current?.review;
  const risk = r ? RISK[r.risk] : undefined;
  const missingDeposit = !!r && r.depositFen === null;

  /** 回到左侧文本输入框：滚动到视野并聚焦。 */
  const backToInput = () => {
    const input = document.getElementById("contract") as HTMLTextAreaElement | null;
    input?.scrollIntoView({ block: "center", behavior: "smooth" });
    input?.focus();
  };

  return (
    <div className="view">
      {/* 左：合同纸（可编辑） */}
      <main className="doc-col">
        <div className="doc-head">
          <div className="l">
            <b>租赁合同</b>
            <span>{r ? "合成样例 · 已审查" : "选择样例或输入合成合同"}</span>
          </div>
          <div className="tool" aria-hidden="true">
            <span className={r ? "on" : ""}>风险标注</span>
            <span>押金提取</span>
            <span>原因</span>
          </div>
        </div>

        {Object.keys(info.examples).length > 0 && (
          <>
            <p className="mb-2 text-[11.5px] text-muted-foreground">选择合成样例（点击填入下方文本）</p>
            <div className="chips">
              {Object.entries(info.examples).map(([key, value]) => {
                const pressed = text === value;
                return (
                  <button
                    key={key}
                    type="button"
                    className={"chip" + (pressed ? " on" : "")}
                    aria-pressed={pressed}
                    onClick={() => setText(value)}
                  >
                    {examples[key] ?? key}
                  </button>
                );
              })}
            </div>
          </>
        )}

        <label htmlFor="contract" className="sr-only">合成合同文本</label>
        <textarea
          id="contract"
          value={text}
          rows={9}
          maxLength={12000}
          className="sheet sheet-input"
          placeholder="请选择样例，或输入用于新案件的合成合同。"
          onChange={e => setText(e.target.value)}
        />
        <p className="doc-helper">仅使用合成文本；不要输入真实合同或个人信息。</p>
        <div className="doc-actions">
          <Button
            className="h-11 rounded-xl px-5"
            disabled={!text.trim()}
            onClick={() => run(async () => {
              setCase(await json<Case>("/reviews", { text } satisfies Schema["ReviewInput"]));
            })}
          >
            {r ? "审查并新建案件" : "审查合同"}
          </Button>
          {r && (
            <Button variant="ghost" className="h-11 rounded-xl px-3" onClick={backToInput}>
              <ArrowLeft className="size-4" aria-hidden="true" />
              回到文本输入
            </Button>
          )}
        </div>
        <p className="doc-helper">当前案件保留上次审查结果。修改文本后再次审查会创建新案件。</p>
      </main>

      {/* 右：审阅意见（文档批注） */}
      <aside className="side">
        {agent}
        <div className="side-title">
          <b>审阅意见</b>
          <span>{r ? "1 条 · 自然损耗" : "等待审查"}</span>
        </div>
        <section className="review">
          <div className="rev-head">
            <span className="flag" style={{ background: risk?.flag ?? "var(--lg-line-2)" }} />
            合同审查
            {r && <span className="rv">规则 {r.ruleVersion}</span>}
          </div>
          <div className="rev-body">
            {r && risk ? (
              <>
                <div className="risk-line" style={risk.box}>
                  <risk.Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                  <div>
                    <b style={risk.title}>{risk.label}</b>
                    {risk.meaning}
                  </div>
                </div>

                {r.risk === "review" && (
                  <div className="mt-3 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2.5 text-[12px] leading-6 text-amber-900">
                    <b className="block text-[12.5px]">待复核 ≠ 没有风险</b>
                    该条款尚未被判定，不能当作「无风险」；请人工确认或补充更明确的条款。
                  </div>
                )}

                <div className="qbox">
                  <small>触发原句</small>
                  <div>{r.clauseRef ?? "未定位到唯一的自然损耗条款。"}</div>
                </div>

                <div className="extract">
                  <div>
                    <small>合同押金</small>
                    <span className="text-[11px] text-[var(--lg-dim)]">押金只看「押金」条款；月租不计入押金核算。</span>
                  </div>
                  <b>{r.depositFen === null ? "待补充" : money(r.depositFen)}</b>
                </div>

                {r.depositRef ? (
                  <div className="qbox" style={{ marginTop: 8 }}>
                    <small>押金原句</small>
                    <div>{r.depositRef}</div>
                  </div>
                ) : (
                  <p className="mt-2.5 text-sm font-medium text-amber-900">未找到明确的押金条款。</p>
                )}

                <p className="next-hint" style={{ textAlign: "left", marginTop: 10 }}>
                  {r.coverage === "complete" ? "押金与自然损耗条款均已定位。" : "字段不全，请核对合同文本。"}
                </p>

                {missingDeposit && (
                  <div className="mt-3 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2.5 text-[12px] leading-6 text-amber-900">
                    <b className="block text-[12.5px]">缺少押金，无法计算返还区间</b>
                    <p className="mt-0.5">风险与原句仍保留在上方；请在左侧补上押金条款后重新审查。</p>
                    <Button variant="outline" className="mt-2 h-9 rounded-lg bg-white/70" onClick={backToInput}>
                      回到文本输入修改
                    </Button>
                  </div>
                )}
              </>
            ) : (
              <div className="text-[12.5px] leading-7 text-muted-foreground">
                <p>选择一个样例或修改文本，检查押金金额和自然损耗责任。</p>
                <div className="mt-3 rounded-lg border border-border bg-[#fdfbf6] p-3">
                  <span className="font-mono text-[10px] font-semibold text-primary">01</span>
                  <strong className="mt-1 block text-[12.5px] text-foreground">定位押金</strong>
                  <p className="mt-0.5 text-[11.5px]">保留原句，区分每月租金和合同押金。</p>
                </div>
                <div className="mt-2 rounded-lg border border-border bg-[#fdfbf6] p-3">
                  <span className="font-mono text-[10px] font-semibold text-primary">02</span>
                  <strong className="mt-1 block text-[12.5px] text-foreground">检查自然损耗条款</strong>
                  <p className="mt-0.5 text-[11.5px]">识别赔偿、免责与待复核三类表述。</p>
                </div>
              </div>
            )}
          </div>
        </section>
        <div className="side-note">
          <b>关于标注</b>
          左侧是合成合同文本，右侧只定位原句、不替代法律判断；合同与押金金额均为合成数据。
        </div>
      </aside>
    </div>
  );
}
