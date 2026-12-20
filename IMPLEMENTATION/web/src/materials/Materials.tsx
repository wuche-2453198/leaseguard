import { useState } from "react";
import { ClipboardCheck, Download, FileText, FolderDown, ListChecks } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Separator } from "@/components/ui/separator";
import { json, money, request, type Schema, type Workspace } from "../shared";

const checks = {
  facts: "事实和证据引用正确",
  amount: "金额与核算版本一致",
  purpose: "确认诉求和材料用途",
} as const;

export default function Materials({ current, run }: Workspace) {
  const { snapshot: s } = current;
  const { reconVersion } = s;
  const path = "/cases/" + s.caseId;
  const [packet, setPacket] = useState<Schema["Packet"]>();
  const [checked, setChecked] = useState<Schema["Checks"]>({ facts: false, amount: false, purpose: false });
  const [done, setDone] = useState(false);

  async function download() {
    if (!packet) return;
    const release = await json<Schema["Release"]>(path + "/packets/" + packet.packetId + "/export", checked);
    const response = await request(path + "/downloads/" + release.downloadId);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(await response.blob());
    link.download = "LeaseGuard-v" + packet.reconVersion + ".txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
    setDone(true);
  }

  const allChecked = Object.values(checked).every(Boolean);

  return (
    <div className="grid gap-4 lg:grid-cols-[1.05fr_1fr] lg:items-start">
      {/* 左：组装与逐项确认 */}
      <Card className="rounded-2xl border-border/80">
        <CardHeader>
          <div className="flex items-center gap-2.5">
            <span className="flex size-9 items-center justify-center rounded-xl bg-accent text-accent-foreground">
              <ClipboardCheck className="size-4.5" aria-hidden="true" />
            </span>
            <div>
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.14em] text-muted-foreground">03 / 争议材料</p>
              <CardTitle className="mt-0.5 text-[17px] font-semibold tracking-tight">整理人民调解材料</CardTitle>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap items-center gap-x-5 gap-y-1 rounded-xl border bg-card px-3.5 py-3 text-sm">
            <span className="font-medium tabular-nums">
              {s.rangeFen ? "参考返还区间 " + s.rangeFen.map(money).join(" – ") : "当前没有可用的核算结果。"}
            </span>
            <span className="text-xs text-muted-foreground">
              {s.gaps.length ? "待补材料 · " + s.gaps.join("、") : "入住对照已补齐"}
            </span>
          </div>

          {s.nextAction !== "assemble" ? (
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5">
              <blockquote className="break-words text-sm leading-6 text-amber-900">
                {s.nextAction === "confirm" ? "新版尚未确认，请先确认核算。" : "存证已变化，请先重新核算。"}
                {current.source === "fixture" && import.meta.env.MODE !== "mock" && " 独立开发时可直接载入新版已确认样例。"}
              </blockquote>
            </div>
          ) : !packet ? (
            <Button
              className="h-11 rounded-xl px-5"
              onClick={() => run(async () => {
                if (reconVersion !== null) {
                  setPacket(await json<Schema["Packet"]>(path + "/packets", {
                    inputRev: s.inputRev,
                    reconVersion,
                  } satisfies Schema["Reference"]));
                }
              })}
            >
              组装材料 v{reconVersion}
            </Button>
          ) : (
            <>
              <Separator />
              <p className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                <ListChecks className="size-3.5" aria-hidden="true" />
                逐项核对后才可下载
              </p>
              <div className="space-y-2">
                {(Object.keys(checks) as (keyof typeof checks)[]).map(key => (
                  <label key={key} className="flex items-start gap-2.5 rounded-xl border bg-card p-3 text-sm leading-6">
                    <Checkbox
                      className="mt-0.5"
                      checked={checked[key]}
                      onCheckedChange={v => setChecked({ ...checked, [key]: v === true })}
                    />
                    {checks[key]}
                  </label>
                ))}
              </div>
              <Button
                className="h-11 rounded-xl px-5"
                disabled={!allChecked}
                onClick={() => run(download)}
              >
                <Download className="size-4" aria-hidden="true" />
                确认并下载 TXT
              </Button>
              {done && (
                <p role="status" className="text-sm text-muted-foreground">
                  已发起下载，请核对本地文件。系统不会代为提交。
                </p>
              )}
            </>
          )}
        </CardContent>
      </Card>

      {/* 右：预览与本页信息 */}
      <Card className="rounded-2xl border-border/80">
        <CardHeader>
          <div className="flex items-center gap-2.5">
            <span className="flex size-9 items-center justify-center rounded-xl bg-accent text-accent-foreground">
              <FileText className="size-4.5" aria-hidden="true" />
            </span>
            <div>
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.14em] text-muted-foreground">本机下载 / 文本预览</p>
              <CardTitle className="mt-0.5 text-[17px] font-semibold tracking-tight">
                {packet ? "材料草稿 v" + packet.reconVersion : "待组装"}
              </CardTitle>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          <dl className="grid grid-cols-2 gap-x-4 gap-y-2.5 rounded-xl border bg-muted/30 p-3.5 text-sm">
            <div>
              <dt className="text-[11px] text-muted-foreground">核算版本</dt>
              <dd className="mt-0.5 font-medium">
                {packet
                  ? "v" + packet.reconVersion
                  : reconVersion !== null
                    ? "v" + reconVersion + "（已确认 " + (s.confirmedVersion !== null ? "v" + s.confirmedVersion : "未确认") + "）"
                    : "尚未核算"}
              </dd>
            </div>
            <div>
              <dt className="text-[11px] text-muted-foreground">证据缺口</dt>
              <dd className="mt-0.5 font-medium">{s.gaps.length ? s.gaps.join("、") : "无"}</dd>
            </div>
            <div>
              <dt className="text-[11px] text-muted-foreground">文件去向</dt>
              <dd className="mt-0.5 font-medium">本机下载 TXT，不代为提交</dd>
            </div>
            <div>
              <dt className="text-[11px] text-muted-foreground">材料通道</dt>
              <dd className="mt-0.5 font-medium">{packet?.channel ?? "人民调解"}</dd>
            </div>
          </dl>

          {packet ? (
            <div className="overflow-hidden rounded-xl border">
              <div className="flex items-center gap-1.5 border-b bg-muted/50 px-3 py-2 text-[11px] text-muted-foreground">
                <FolderDown className="size-3.5" aria-hidden="true" />
                合成材料预览（只读）
              </div>
              <pre className="max-h-96 overflow-auto whitespace-pre-wrap break-words bg-card p-3.5 text-[13px] leading-7">
                {packet.body}
              </pre>
            </div>
          ) : (
            <p className="text-sm leading-6 text-muted-foreground">
              组装后可核对事实时间线、合同依据和证据引用。导出和下载时会分别复核版本。
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
