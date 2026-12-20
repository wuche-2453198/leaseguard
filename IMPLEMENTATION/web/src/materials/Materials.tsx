import { useState, type ReactNode } from "react";
import { Download, ListChecks } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { json, money, request, type Schema, type Workspace } from "../shared";

const checks = {
  facts: "事实和证据引用正确",
  amount: "金额与核算版本一致",
  purpose: "确认诉求和材料用途",
} as const;

export default function Materials({ current, run, agent }: Workspace & { agent?: ReactNode }) {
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
    <div className="view">
      {/* 左：组装与逐项确认 */}
      <main className="doc-col">
        <div className="doc-head">
          <div className="l"><b>争议材料</b><span>人民调解 · 本机下载</span></div>
          <div className="tool" aria-hidden="true"><span className="on">逐项核对</span><span>文本预览</span></div>
        </div>

        <div className="paper-card">
          <h3>确认清单 <span className="k">MATERIAL v{reconVersion ?? "—"}</span></h3>

          <div className="flex flex-wrap items-center gap-x-5 gap-y-1 rounded-lg border border-border bg-[#fdfbf6] px-3.5 py-2.5 text-[12.5px]">
            <span className="font-medium tabular-nums">
              {s.rangeFen ? "参考返还区间 " + s.rangeFen.map(money).join(" – ") : "当前没有可用的核算结果。"}
            </span>
            <span className="text-[11px] text-muted-foreground">
              {s.gaps.length ? "待补材料 · " + s.gaps.join("、") : "入住对照已补齐"}
            </span>
          </div>

          {s.nextAction !== "assemble" ? (
            <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50/70 px-3.5 py-2.5">
              <blockquote className="break-words text-[12.5px] leading-6 text-amber-900">
                {s.nextAction === "confirm" ? "新版尚未确认，请先确认核算。" : "存证已变化，请先重新核算。"}
                {current.source === "fixture" && import.meta.env.MODE !== "mock" && " 独立开发时可直接载入新版已确认样例。"}
              </blockquote>
            </div>
          ) : !packet ? (
            <div className="mt-4">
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
            </div>
          ) : (
            <>
              <p className="mt-4 flex items-center gap-1.5 text-[10.5px] font-medium uppercase tracking-[0.08em] text-muted-foreground">
                <ListChecks className="size-3.5" aria-hidden="true" />逐项核对后才可下载
              </p>
              <div className="mt-1.5">
                {(Object.keys(checks) as (keyof typeof checks)[]).map(key => (
                  <label key={key} className="mat-check">
                    <Checkbox
                      className="mt-0.5"
                      checked={checked[key]}
                      onCheckedChange={v => setChecked({ ...checked, [key]: v === true })}
                    />
                    {checks[key]}
                  </label>
                ))}
              </div>
              <div className="mt-3">
                <Button className="h-11 rounded-xl px-5" disabled={!allChecked} onClick={() => run(download)}>
                  <Download className="size-4" aria-hidden="true" />
                  确认并下载 TXT
                </Button>
              </div>
              <p className="doc-helper">导出与下载时会分别复核版本；系统不会代为提交。</p>
              {done && (
                <p role="status" className="mt-2 text-[12px] text-muted-foreground">
                  已发起下载，请核对本地文件。系统不会代为提交。
                </p>
              )}
            </>
          )}
        </div>
      </main>

      {/* 右：材料草稿与元信息 */}
      <aside className="side">
        {agent}
        <div className="side-title"><b>材料草稿</b><span>{packet ? "v" + packet.reconVersion : "待组装"}</span></div>
        <section className="review">
          <div className="rev-head">
            <span className="flag" style={{ background: packet ? "var(--lg-green)" : "var(--lg-line-2)" }} />
            {packet ? "材料草稿 v" + packet.reconVersion : "待组装"}
            <span className="rv">只读预览</span>
          </div>
          <div className="rev-body space-y-3">
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2.5 rounded-lg border border-border bg-[#fdfbf6] p-3 text-[12px]">
              <div>
                <dt className="text-[10.5px] text-muted-foreground">核算版本</dt>
                <dd className="mt-0.5 font-medium">
                  {packet
                    ? "v" + packet.reconVersion
                    : reconVersion !== null
                      ? "v" + reconVersion + "（" + (s.confirmedVersion !== null ? "已确认 v" + s.confirmedVersion : "未确认") + "）"
                      : "尚未核算"}
                </dd>
              </div>
              <div>
                <dt className="text-[10.5px] text-muted-foreground">证据缺口</dt>
                <dd className="mt-0.5 font-medium">{s.gaps.length ? s.gaps.join("、") : "无"}</dd>
              </div>
              <div>
                <dt className="text-[10.5px] text-muted-foreground">文件去向</dt>
                <dd className="mt-0.5 font-medium">本机下载 TXT，不代为提交</dd>
              </div>
              <div>
                <dt className="text-[10.5px] text-muted-foreground">材料通道</dt>
                <dd className="mt-0.5 font-medium">{packet?.channel ?? "人民调解"}</dd>
              </div>
            </dl>

            {packet ? (
              <div>
                <p className="mb-1.5 text-[10.5px] uppercase tracking-[0.08em] text-muted-foreground">合成材料预览（只读）</p>
                <pre className="doc-pre max-h-96 overflow-auto">{packet.body}</pre>
              </div>
            ) : (
              <p className="text-[12px] leading-6 text-muted-foreground">
                组装后可核对事实时间线、合同依据和证据引用。
              </p>
            )}
          </div>
        </section>
      </aside>
    </div>
  );
}
