import { useState } from "react";
import { itemLabel, json, money, type Case, type Schema, type Workspace } from "./shared";

type Focus = Schema["Focus"];
type Item = Schema["Item"];
type Kind = Schema["ItemArchive"]["kind"];
type Change = Schema["ItemArchive"] | Schema["ItemCheck"];
const labels = {photo:"入住照片", checklist:"交接清单", breakdown:"费用明细", invoice:"维修凭证"};
const support = {full:"支持", partial:"部分支持", insufficient:"暂不计扣"};
const status = {
  uncollected:"尚未提供本案清单，暂停核算。可选择带物件的合成样例另建案件。",
  choose:"请选择本次要核对的项目。每次只追问一项，切换后仍可回来继续。",
  missing:"还有材料待补充。能提供的材料需要另行归档。",
  pending:"本项已归档，等待模拟人工核对。",
  checked:"本项已核对，已停止追问。可自行切换到其他项目。",
  paused:"已暂停物件追问。重新选中项目可以继续。"
};
const id = (focus:Focus) => focus.claimId ?? focus.itemId;

function RecordRow({item, kind, workspace}: {item:Item; kind:Kind; workspace:Workspace}) {
  const {current, run, setCase}=workspace;
  const s=current.snapshot;
  const record=item.records?.find(r=>r.kind===kind);
  const [checked,setChecked]=useState(false);
  function send() {
    if (!s.agent || !checked) return;
    const base={runId:s.agent.runId,expectedProgressRev:s.progressRev,inputRev:s.inputRev,
      requestId:crypto.randomUUID(),focus:item.focus,sourceChecked:checked};
    const body:Change=record ? {...base,action:"check_item",ref:record.ref} :
      {...base,action:"archive_item",kind};
    run(async()=>setCase(await json<Case>("/cases/"+s.caseId+"/evidence",body)));
  }
  return <details className="record">
    <summary>{labels[kind]} <span>{record?.checked?"已核对":record?"已归档，待核对":"待归档"}</span></summary>
    <p>{record?.summary ?? item.samples?.[kind]}</p>
    {record && <small>材料编号 {record.ref}</small>}
    {!record?.checked && <>
      <label><input type="checkbox" checked={checked} onChange={e=>setChecked(e.target.checked)}/>
        {record?"已核对物件与材料，采用模拟复核结果":"已核对合成样例的来源和物件"}</label>
      {record && item.checkedSupport && <p>本项全部核对后，模拟人工判断为“{support[item.checkedSupport]}”。</p>}
      <button className="soft" disabled={!checked} onClick={send}>
        {record?"模拟人工核对":"归档"}{labels[kind]}
      </button>
    </>}
  </details>;
}

export default function ItemPanel({workspace,select}:{workspace:Workspace;select:(f:Focus|null)=>void}) {
  const {current}=workspace;
  const {inventory,snapshot:s}=current;
  const plan=s.agent?.itemPlan;
  if (!plan || !inventory) return null;
  const item=inventory.find(i=>plan.focus && id(i.focus)===id(plan.focus));
  const order=s.agent?.guidance?.questions.map(q=>q.id) ?? [];
  const rank=(k:Kind)=>order.includes(k)?order.indexOf(k):3;
  return <section className="item-panel" aria-label="按物件核对">
    <div className="bar"><h3>本次核对哪一项？</h3>
      {item && <button className="soft" onClick={()=>select(null)}>暂停追问</button>}</div>
    <div className="item-picker">{inventory.map(i=>{
      const claim=current.claims.find(c=>c.claimId && c.claimId===i.focus.claimId);
      return <button key={id(i.focus)} aria-pressed={item===i} className="soft" disabled={item===i}
        onClick={()=>select(i.focus)}>
        {itemLabel(i)}{claim?" "+money(claim.amountFen):" · 入住对照"}
      </button>;
    })}</div>
    <p role="status">{status[plan.inventoryStatus]}</p>
    {item && item.required.length>0 && <>
      <div className="records">{[...item.required].sort((a,b)=>rank(a)-rank(b)).map(k=>
        <RecordRow key={id(item.focus)+k+s.inputRev} kind={k} item={item} workspace={workspace}/>
      )}</div>
      <small>展开材料可查看合成内容。每次归档或模拟核对都会更新依据，旧核算和下载凭证随即失效。</small>
    </>}
  </section>;
}
