import { useState } from "react";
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
      <Card>
        <CardHeader>
          <p className="font-mono text-xs tracking-wide text-muted-foreground">03 / 争议材料</p>
          <CardTitle>整理人民调解材料</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="rounded-lg border p-3 text-sm">
            <p>
              {s.rangeFen
                ? "参考返还区间 " + s.rangeFen.map(money).join(" – ")
                : "当前没有可用的核算结果。"}
            </p>
            <p className="mt-1 text-muted-foreground">
              {s.gaps.length ? "待补材料 · " + s.gaps.join("、") : "入住对照已补齐"}
            </p>
          </div>

          {s.nextAction !== "assemble" ? (
            <blockquote className="break-words rounded-md border-l-2 border-amber-500 bg-amber-50/60 px-3 py-2 text-sm leading-6">
              {s.nextAction === "confirm" ? "新版尚未确认，请先确认核算。" : "存证已变化，请先重新核算。"}
              {current.source === "fixture" && import.meta.env.MODE !== "mock" && " 独立开发时可直接载入新版已确认样例。"}
            </blockquote>
          ) : !packet ? (
            <Button
              className="h-11 px-5"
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
              <div className="space-y-3">
                {(Object.keys(checks) as (keyof typeof checks)[]).map(key => (
                  <label key={key} className="flex items-start gap-2 text-sm leading-6">
                    <Checkbox
                      checked={checked[key]}
                      onCheckedChange={v => setChecked({ ...checked, [key]: v === true })}
                    />
                    {checks[key]}
                  </label>
                ))}
              </div>
              <Button
                className="h-11 px-5"
                disabled={!allChecked}
                onClick={() => run(download)}
              >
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
      <Card>
        <CardHeader>
          <p className="font-mono text-xs tracking-wide text-muted-foreground">本机下载 / 文本预览</p>
          <CardTitle>{packet ? "材料草稿 v" + packet.reconVersion : "待组装"}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <dl className="grid gap-2 rounded-lg border p-3 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-xs text-muted-foreground">核算版本</dt>
              <dd className="font-medium">
                {packet
                  ? "v" + packet.reconVersion
                  : reconVersion !== null
                    ? "v" + reconVersion + "（已确认 " + (s.confirmedVersion !== null ? "v" + s.confirmedVersion : "未确认") + "）"
                    : "尚未核算"}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">证据缺口</dt>
              <dd className="font-medium">{s.gaps.length ? s.gaps.join("、") : "无"}</dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">文件去向</dt>
              <dd className="font-medium">本机下载 TXT，不代为提交</dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">材料通道</dt>
              <dd className="font-medium">{packet?.channel ?? "人民调解"}</dd>
            </div>
          </dl>

          {packet ? (
            <pre className="max-h-96 overflow-auto whitespace-pre-wrap break-words rounded-lg border bg-muted/40 p-3 text-sm leading-6">
              {packet.body}
            </pre>
          ) : (
            <p className="text-sm text-muted-foreground">
              组装后可核对事实时间线、合同依据和证据引用。导出和下载时会分别复核版本。
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
