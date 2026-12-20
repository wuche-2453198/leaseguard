/** Fixed, local interaction examples for frontend-only development. */
import { randomUUID } from "node:crypto";
import type { Case, Schema } from "./src/shared";

type Item = Schema["Item"];
type Kind = Schema["ItemArchive"]["kind"];
type Row = Pick<Item, "name"|"location"|"samples"|"checkedSupport"> & {
  object:string; claim:[number, Schema["Claim"]["support"]]|null;
};
export type Sample = Schema["InventoryExample"] & {items: Row[]};
const prompts = {
  invoice:"有对应费用的发票或维修凭证吗？", breakdown:"对方提供了逐项列出费用的扣款清单吗？",
  photo:"有能看清当时状况的入住照片吗？", checklist:"入住交接清单上有这处损坏的记录吗？",
};
export function sampleCase(sample: Sample): Case {
  const caseId=randomUUID();
  const ids = new Map<string,string>();
  const claims: Case["claims"]=[];
  const inventory = sample.items.map(row=>{
    const itemId=ids.get(row.object) ?? randomUUID();
    ids.set(row.object,itemId);
    const claimId=row.claim ? randomUUID() : null;
    if (row.claim) claims.push({itemId,claimId,name:row.name,amountFen:row.claim[0],support:row.claim[1]});
    const required:Kind[] = !row.claim ? ["photo","checklist"] : row.claim[1]==="full" ? [] :
      row.name==="换锁" ? ["breakdown","invoice"] : ["invoice","breakdown"];
    return {focus:{itemId,claimId},name:row.name,location:row.location,required,
      samples:row.samples,checkedSupport:row.checkedSupport,records:[]};
  });
  const clauseRef=sample.text.split("。").at(-2)+"。";
  const entry:Case={claims,inventory,source:"fixture",review:{
    caseId,contractVersion:1,clauseRef,ruleVersion:"fixture",risk:"clear",coverage:"complete",
    depositRef:sample.text.split("。")[0]+"。",depositFen:Number(sample.text.match(/押金为(\d+)/)?.[1])*100,
  },snapshot:{
    caseId,clauseRef,inputRev:1,contractVersion:1,progressRev:1,evidenceVersion:1,
    evidenceRefs:[],gaps:[],rangeFen:null,confirmedVersion:null,reconVersion:null,nextAction:"recalculate",
    agent:{runId:randomUUID(),status:"ready",reasonCode:"fixture",remainingSteps:6,steps:[],todos:[],
      itemPlan:{sourceInputRev:1,inventoryStatus:"choose",source:"fixture"}},
  }};
  refresh(entry);
  return entry;
}
const outstanding=(i:Item)=>i.required.filter(k=>!i.records?.some(r=>r.kind===k && r.checked));
function refresh(c:Case) {
  const s=c.snapshot, a=s.agent!, plan=a.itemPlan!;
  s.gaps=c.inventory!.filter(i=>outstanding(i).length).map(i=>i.location+" · "+i.name);
  const i=c.inventory!.find(i=>i.focus.itemId===plan.focus?.itemId && i.focus.claimId===plan.focus.claimId);
  a.guidance=null;
  plan.refs=i?.records?.map(r=>r.ref) ?? [];
  plan.sourceInputRev=s.inputRev;
  if (!i) return;
  const pending=i.required.filter(k=>!i.records?.some(r=>r.kind===k));
  plan.inventoryStatus=pending.length?"missing":outstanding(i).length?"pending":"checked";
  if (pending.length) a.guidance={sourceInputRev:s.inputRev,status:"asking",source:"fixture",nextTip:"",
    gap:i.focus.claimId?"deduction":"condition",tool:i.focus.claimId?"claim_support":"evidence_gaps",
    finding:"模拟核对 "+i.location+" · "+i.name,questions:pending.map(id=>({id,text:prompts[id]}))};
}
export function itemChange(c:Case, cmd:Schema["SelectFocus"]|Schema["ItemArchive"]|Schema["ItemCheck"]){
  const s=c.snapshot, a=s.agent, plan=a?.itemPlan;
  if (!plan || !a || cmd.inputRev!==s.inputRev || cmd.runId!==a.runId || cmd.expectedProgressRev!==s.progressRev) return false;
  const i=c.inventory?.find(i=>i.focus.itemId===cmd.focus?.itemId && i.focus.claimId===cmd.focus.claimId);
  if (cmd.action==="select_focus"){
    if (cmd.focus && !i) return false;
    plan.focus=cmd.focus;
    if (!cmd.focus) plan.inventoryStatus="paused";
  } else {
    if (!i || !cmd.sourceChecked || i.focus.itemId!==plan.focus?.itemId || i.focus.claimId!==plan.focus.claimId) return false;
    if(cmd.action==="archive_item"){
      if(!i.required.includes(cmd.kind)||i.records?.some(r=>r.kind===cmd.kind))return false;
      const ref=randomUUID();
      i.records!.push({ref,kind:cmd.kind,summary:i.samples![cmd.kind],checked:false});
      s.evidenceRefs.push(ref);
    } else if(cmd.action==="check_item"){
      const r=i.records?.find(r=>r.ref===cmd.ref);
      if(!r || r.checked)return false;
      r.checked=true;
      const claim=c.claims.find(cl=>cl.claimId===i.focus.claimId);
      if (!outstanding(i).length && claim && i.checkedSupport) claim.support=i.checkedSupport;
    } else return false;
    s.inputRev++; s.evidenceVersion++;
    s.rangeFen=s.confirmedVersion=s.reconVersion=null;
    s.nextAction="recalculate";
    a.status="ready"; a.todos=[];
    if(s.handoff)s.handoff.outdated=true;
  }
  refresh(c);
  s.progressRev++;
  return true;
}
