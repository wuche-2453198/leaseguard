import { useState } from "react";
import { json, money, request, type Schema, type Workspace } from "../shared";

const checks = { facts: "事实和证据引用正确", amount: "金额与核算版本一致", purpose: "确认诉求和材料用途" };

export default function Materials({ current, run }: Workspace) {
  const { snapshot: s } = current;
  const { reconVersion, inputRev } = s;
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
  return <div className="columns">
    <section>
      <span className="kicker">03 / 争议材料</span>
      <h2>整理人民调解材料</h2>
      <p>{s.rangeFen ? "参考返还区间 " + s.rangeFen.map(money).join(" – ") : "当前没有可用的核算结果。"}</p>
      <p>{current.inventory?.length === 0 ? "尚无清单" : s.gaps.length ? "待补或待核对 · " + s.gaps.join("、") : current.inventory ? "清单已核对" : "入住对照已补齐"}</p>
      {s.nextAction !== "assemble" ? <blockquote>
        {s.nextAction === "confirm" ? "新版尚未确认，请先确认核算。" : "存证已变化，请先重新核算。"}
        {current.source === "fixture" && import.meta.env.MODE !== "mock" && " 独立开发时可直接载入新版已确认样例。"}
      </blockquote> : !packet ?
        <button onClick={() => run(async () => {
          if (reconVersion !== null) setPacket(await json<Schema["Packet"]>(path + "/packets",
            { inputRev, reconVersion } satisfies Schema["Reference"]));
        })}>组装材料 v{reconVersion}</button> :
        <>
          {(Object.keys(checks) as (keyof typeof checks)[]).map(key => <label key={key}>
            <input type="checkbox" checked={checked[key]} onChange={e => setChecked({ ...checked, [key]: e.target.checked })}/>
            {checks[key]}
          </label>)}
          <button disabled={!Object.values(checked).every(Boolean)} onClick={() => run(download)}>确认并下载 TXT</button>
          {done && <p role="status">已发起下载，请核对本地文件。系统不会代为提交。</p>}
        </>}
    </section>
    <section>
      <span className="kicker">本机下载 / 文本预览</span>
      <h2>{packet ? "材料草稿 v" + packet.reconVersion : "待组装"}</h2>
      {packet ? <pre>{packet.body}</pre> : <p>组装后可核对事实时间线、合同依据和证据引用。导出和下载时会分别复核版本。</p>}
    </section>
  </div>;
}
