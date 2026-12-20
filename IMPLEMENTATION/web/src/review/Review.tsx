import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Textarea } from "@/components/ui/textarea";
import { examples, json, money, type Case, type Info, type Schema, type Task } from "../shared";

type Props = { text: string; setText: (text: string) => void; info: Info; run: Task; current?: Case; setCase: (value: Case) => void };

const RISK = {
  hit: {
    label: "命中赔偿风险",
    meaning: "合同把自然损耗的修复责任写在了租客（乙方）身上。签约前可以争取改为「正常损耗由出租人承担」。",
    className: "border-red-200 bg-red-50 text-red-800",
  },
  clear: {
    label: "未命中本条规则",
    meaning: "合同明确写了自然损耗不由租客赔偿。这不代表合同其他条款都没有风险。",
    className: "border-emerald-200 bg-emerald-50 text-emerald-800",
  },
  review: {
    label: "责任需人工复核",
    meaning: "条款表述不明确（例如「双方另行协商」），系统没有判定它构成风险。待复核不等于没有风险，请人工确认。",
    className: "border-amber-200 bg-amber-50 text-amber-900",
  },
} as const;

export default function Review({ text, setText, info, run, current, setCase }: Props) {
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
    <div className="grid gap-4 lg:grid-cols-[1.05fr_1fr] lg:items-start">
      {/* 左：合同文本 */}
      <Card>
        <CardHeader>
          <p className="font-mono text-xs tracking-wide text-muted-foreground">01 / 合同审查</p>
          <CardTitle>核对租赁条款</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <p className="mb-2 text-sm text-muted-foreground">选择合成样例（点击填入下方文本）</p>
            <div className="flex flex-wrap gap-2">
              {Object.entries(info.examples).map(([key, value]) => (
                <Button
                  key={key}
                  variant="outline"
                  size="sm"
                  className="h-9 aria-pressed:border-primary aria-pressed:bg-primary/10"
                  aria-pressed={text === value}
                  onClick={() => setText(value)}
                >
                  {examples[key] ?? key}
                </Button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <label htmlFor="contract" className="text-sm font-medium">合成合同文本</label>
            <Textarea
              id="contract"
              value={text}
              rows={8}
              maxLength={12000}
              className="min-h-40"
              placeholder="请选择样例，或输入用于新案件的合成合同。"
              onChange={e => setText(e.target.value)}
            />
            <p className="text-xs text-muted-foreground">仅使用合成文本；不要输入真实合同或个人信息。</p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              className="h-11 px-5"
              disabled={!text.trim()}
              onClick={() => run(async () => {
                setCase(await json<Case>("/reviews", { text } satisfies Schema["ReviewInput"]));
              })}
            >
              {r ? "审查并新建案件" : "审查合同"}
            </Button>
            {r && (
              <Button variant="ghost" className="h-11" onClick={backToInput}>
                回到文本输入
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* 右：审查结果 */}
      <Card>
        <CardHeader>
          <p className="font-mono text-xs tracking-wide text-muted-foreground">审查结果 / 自然损耗</p>
          {r ? (
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="outline" className={risk!.className}>{risk!.label}</Badge>
              <span className="font-mono text-xs text-muted-foreground">规则版本 {r.ruleVersion}</span>
            </div>
          ) : (
            <CardTitle>待审查</CardTitle>
          )}
        </CardHeader>
        <CardContent className="space-y-4">
          {r ? (
            <>
              <p className="text-sm leading-6">{risk!.meaning}</p>

              {r.risk === "review" && (
                <Alert className="border-amber-300 bg-amber-50 text-amber-900">
                  <AlertTitle>待复核 ≠ 没有风险</AlertTitle>
                  <AlertDescription>
                    该条款尚未被判定，不能当作「无风险」；请人工确认或补充更明确的条款。
                  </AlertDescription>
                </Alert>
              )}

              <Separator />

              <div>
                <h3 className="text-sm font-medium">触发原句</h3>
                <blockquote className="mt-2 break-words rounded-md border-l-2 border-primary bg-muted/60 px-3 py-2 text-sm leading-6">
                  {r.clauseRef ?? "未定位到唯一的自然损耗条款。"}
                </blockquote>
              </div>

              <div className="rounded-lg border p-3">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <span className="text-sm text-muted-foreground">合同押金</span>
                  <span className="text-2xl font-semibold tabular-nums">
                    {r.depositFen === null ? "待补充" : money(r.depositFen)}
                  </span>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">押金只看「押金」条款；月租不计入押金核算。</p>
                {r.depositRef ? (
                  <blockquote className="mt-2 rounded-md border-l-2 border-border bg-muted/60 px-3 py-2 text-sm leading-6">
                    {r.depositRef}
                  </blockquote>
                ) : (
                  <p className="mt-2 text-sm text-amber-900">未找到明确的押金条款。</p>
                )}
                <p className="mt-2 text-xs text-muted-foreground">
                  {r.coverage === "complete" ? "押金与自然损耗条款均已定位。" : "字段不全，请核对合同文本。"}
                </p>
              </div>

              {missingDeposit && (
                <Alert className="border-amber-300 bg-amber-50 text-amber-900">
                  <AlertTitle>缺少押金，无法计算返还区间</AlertTitle>
                  <AlertDescription className="space-y-2">
                    <p>风险与原句仍保留在上方；请在左侧补上押金条款后重新审查。</p>
                    <Button variant="outline" className="h-11" onClick={backToInput}>
                      回到文本输入修改
                    </Button>
                  </AlertDescription>
                </Alert>
              )}

              <p className="text-xs text-muted-foreground">当前案件保留上次审查结果。修改文本后再次审查会创建新案件。</p>
            </>
          ) : (
            <>
              <p className="text-sm leading-6">选择一个样例或修改文本，检查押金金额和自然损耗责任。</p>
              <div className="rounded-lg border p-3">
                <b className="font-mono text-xs text-primary">01</b>
                <div className="mt-1">
                  <strong className="text-sm">定位押金</strong>
                  <p className="mt-1 text-sm text-muted-foreground">保留原句，区分每月租金和合同押金。</p>
                </div>
              </div>
              <div className="rounded-lg border p-3">
                <b className="font-mono text-xs text-primary">02</b>
                <div className="mt-1">
                  <strong className="text-sm">检查自然损耗条款</strong>
                  <p className="mt-1 text-sm text-muted-foreground">识别赔偿、免责与待复核三类表述。</p>
                </div>
              </div>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
