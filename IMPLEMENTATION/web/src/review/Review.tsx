import { useState } from "react";
import { examples, json, money, type Case, type Info, type Schema, type Task } from "../shared";

type Props = { text: string; setText: (text: string) => void; info: Info; run: Task; current?: Case; setCase: (value: Case) => void };
const labels = { hit: "命中赔偿风险", clear: "未命中本条规则", review: "责任需人工复核" };

export default function Review({ text, setText, info, run, current, setCase }: Props) {
  const [inventory, setInventory] = useState<Schema["ReviewInput"]["inventory"]>();
  const [goal, setGoal] = useState("");
  const supportsGoal = info.mode === "all";
  const r = current?.review;
  return <div className="columns">
    <section>
      <span className="kicker">01 / 合同审查</span>
      <h2>核对租赁条款</h2>
      <div className="chips">{Object.entries(info.examples).map(([key, value]) =>
        <button key={key} className="soft" aria-pressed={!inventory && text === value} onClick={() => {setText(value); if (inventory) setGoal(""); setInventory(undefined);}}>
          {examples[key] ?? key}
        </button>)}</div>
      {supportsGoal && info.inventories && <>
        <h3>按物件核对 · 合成清单</h3>
        <div className="chips inventory-chips">{Object.entries(info.inventories).map(([key,sample]) =>
          <button key={key} className="soft" aria-pressed={key===inventory}
            onClick={()=>{setText(sample.text);setGoal(sample.goal);setInventory(key as Schema["ReviewInput"]["inventory"]);}}>
            {sample.label}
          </button>)}</div>
      </>}
      <label htmlFor="contract">合成合同文本</label>
      <textarea id="contract" value={text} placeholder="请选择样例，或输入用于新案件的合成合同。" rows={7} maxLength={12000}
        onChange={e => {setText(e.target.value); if (inventory) setGoal(""); setInventory(undefined);}}/>
      {supportsGoal && <details className="agent-goal" open={inventory ? true : undefined}>
        <summary>填写优先诉求（可选）</summary>
        <label htmlFor="goal">这次想先核对什么？</label>
        <small>{import.meta.env.MODE === "mock" ? "独立模式可体验物件清单，或选“押金冲突”填写诉求并体验收据追问。" :
          "用于查找材料缺口、选择核对工具和提问。开启模型时仅本栏文字随指令发给同济平台，请勿填写真实信息。"}</small>
        <textarea id="goal" value={goal} rows={2} maxLength={120} placeholder="例如，入住前地板就有划痕，先核实当时的照片。"
          onChange={e => setGoal(e.target.value)}/>
      </details>}
      <button disabled={!text.trim()} onClick={() => run(async () => {
        const payload = { text, inventory, ...(supportsGoal && goal.trim() ? {goal:goal.trim()} : {}) } satisfies Schema["ReviewInput"];
        setCase(await json<Case>("/reviews", payload));
        if (!inventory) setGoal("");
        else window.scrollTo({top:0});
      })}>{r ? "审查并新建案件" : "审查合同"}</button>
    </section>
    <section>
      <span className="kicker">审查结果 / 自然损耗</span>
      {r ? <>
        <h2 className={r.risk}>{labels[r.risk]}</h2>
        <p>规则 {r.ruleVersion} · {r.coverage === "complete" ? "两项字段均已定位" : "字段不全，请核对"}</p>
        <blockquote>{r.clauseRef || "未定位到唯一的自然损耗条款。"}</blockquote>
        <h3>合同押金</h3>
        <div className="amount">{r.depositFen === null ? "待补充" : money(r.depositFen)}</div>
        <p>{r.depositRef ?? "未找到明确押金，核算将暂停。"}</p>
        <small>当前案件保留上次审查结果。修改文本后再次审查会创建新案件。</small>
      </> : <>
        <h2>待审查</h2>
        <p>选择一个样例或修改文本，检查押金金额和自然损耗责任。</p>
        <div className="preview"><b>01</b><div><strong>定位押金</strong><p>保留原句，区分每月租金和合同押金。</p></div></div>
        <div className="preview"><b>02</b><div><strong>检查自然损耗条款</strong><p>识别赔偿、免责与待复核三类表述。</p></div></div>
      </>}
    </section>
  </div>;
}
