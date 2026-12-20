import { useState } from "react";
import { itemLabel, json, money, type Case, type Schema, type Workspace } from "../shared";

const labels = { full: "支持", partial: "部分支持", insufficient: "暂不计扣" };

export default function Ledger({ current, run, setCase }: Workspace) {
  const { review, snapshot: s, claims } = current;
  const { inputRev, reconVersion } = s;
  const [checked, setChecked] = useState(false);
  const [requestId] = useState(() => crypto.randomUUID());
  type Calls = { "/calculate": Schema["Version"]; "/confirm": Schema["Reference"]; "/evidence": Schema["Archive"] };
  function update<P extends keyof Calls>(path: P, params: Calls[P]) {
    run(async () => setCase(await json<Case>("/cases/" + s.caseId + path, params)));
  }
  return <div className="columns">
    <section>
      <span className="kicker">02 / 押金核算</span>
      <h2>逐项核对扣款</h2>
      <p>{review.depositRef ?? "未获取明确押金，请先补充合同文本。"}</p>
      <table>
        <thead><tr><th>主张</th><th>金额</th><th>人工判断</th></tr></thead>
        <tbody>{claims.map(c => <tr key={c.claimId ?? c.name}>
          <td>{c.name}</td><td>{money(c.amountFen)}</td><td>{labels[c.support]}</td>
        </tr>)}</tbody>
      </table>
      <p>上限扣除有依据的金额，下限再扣除部分支持的金额。{!current.inventory && "地板项暂不计扣。"}</p>
      {s.rangeFen && <>
        <h3>参考返还区间 · v{reconVersion}</h3>
        <div className="amount">{s.rangeFen.map(money).join(" – ")}</div>
      </>}
      {reconVersion === null ?
        <button disabled={current.inventory?.length === 0 || review.depositFen === null || s.agent?.status === "reconciling" || s.agent?.todos.some(t => t.blocks.includes("calculate"))} onClick={() => update("/calculate", { inputRev })}>
          {current.inventory?.length === 0 ? "等待本案清单" : inputRev === 1 ? "计算返还区间" : "按新存证重新核算"}
        </button> : s.confirmedVersion === null ?
        <button onClick={() => update("/confirm", { inputRev, reconVersion })}>
          确认核算 v{reconVersion}
        </button> : <strong className="clear">已确认核算 v{reconVersion}</strong>}
    </section>
    {current.inventory ? <section>
      <span className="kicker">本案材料 / 存证 v{s.evidenceVersion}</span>
      <h2>按物件查看进度</h2>
      {current.inventory.length===0 && <p>本案尚无清单。</p>}
      {current.inventory.map(i=><p key={i.focus.claimId ?? i.focus.itemId}>
        <strong>{itemLabel(i)}</strong><br/>
        {i.required.length===0?"已核对":`已归档 ${i.records?.length??0} / ${i.required.length}，已核对 ${i.records?.filter(r=>r.checked).length??0} 项`}
      </p>)}
      <small>在上方案件助手中选择项目，展开对应材料即可归档和模拟核对。</small>
    </section> : <section>
      <span className="kicker">补充存证 / 入住对照</span>
      <h2>{s.evidenceRefs.length ? "入住旧照已归档" : "地板划痕缺少对照"}</h2>
      <img className="photo" src="/api/v1/sample-photo" alt="合成入住旧照中的地板"/>
      {s.evidenceRefs.length ? <>
        <p>{s.evidenceRefs.join("、")} · 存证 v{s.evidenceVersion}</p>
        <p>旧材料已经失效。即使金额相同，也需要重算并确认新版。</p>
      </> : <>
        <p>归档后，旧核算和材料立即失效。请先完成首版核算。</p>
        <label><input type="checkbox" checked={checked} onChange={e => setChecked(e.target.checked)}/>
          已核对样例来源，确认入住时已有划痕</label>
        <button className="soft" disabled={!checked || !reconVersion} onClick={() => update("/evidence",
          { inputRev, requestId, sourceChecked: checked })}>
          归档入住旧照
        </button>
      </>}
    </section>}
  </div>;
}
