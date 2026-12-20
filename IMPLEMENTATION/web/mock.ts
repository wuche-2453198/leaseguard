/** Development-only UI scenarios. These in-memory results are never used in all mode. */
import { itemChange, sampleCase, type Sample } from "./mock-items";
import { replay } from "./mock-agent";
import { readFileSync } from "node:fs";
import { randomUUID } from "node:crypto";
import type { Plugin } from "vite";
import type { Case, Info, Schema } from "./src/shared";

const read = (path: string) => readFileSync(new URL(path, import.meta.url));
const id = () => randomUUID().replaceAll("-", "");

export function mockApi(): Plugin {
  const samples: Record<string, { text: string; expected: Schema["Review"] }> =
    JSON.parse(read("../contracts/review.json").toString());
  const itemSamples: Record<string,Sample>=JSON.parse(read("../contracts/item-samples.json").toString());
  const guidance = JSON.parse(read("../contracts/guidance.json").toString());
  const conflict = JSON.parse(read("../contracts/agent-fixture.json").toString());
  samples.conflict = { text: conflict.text, expected: conflict.review };
  const { claims, cases: snapshots } = JSON.parse(read("../contracts/snapshots.json").toString());
  const cases = new Map<string, Case>();
  const receipts = new Map<string, string>();
  const packets = new Map<string, Schema["Packet"]>();
  const releases = new Map<string, Schema["Packet"]>();
  const info: Info = { mode: "all", seeds: [],
    inventories:Object.fromEntries(Object.entries(itemSamples).map(([key,{text,goal,label}])=>[key,{text,goal,label}])) ,
    examples: Object.fromEntries(Object.entries(samples).map(([key, sample]) => [key, sample.text])) };

  return {
    name: "leaseguard-ui-scenarios", apply: "serve",
    configureServer(server) {
      server.middlewares.use(async (req, res, next) => {
        const path = req.url || "";
        if (path === "/openapi.json") {
          res.setHeader("Content-Type", "application/json");
          res.end(read("../contracts/openapi.json"));
          return;
        }
        if (!path.startsWith("/api/v1/")) return next();
        res.setHeader("Cache-Control", "no-store");
        const send = (value: unknown, status = 200) => {
          res.writeHead(status, { "Content-Type": "application/json; charset=utf-8" });
          res.end(JSON.stringify(value));
        };
        const stale = () => send({code:"stale", message:"核算依据已更新，请刷新案件并重新确认。"},409);
        const invalid = () => send({code:"invalid", message:"模拟模式仅支持内置样例和当前步骤。"},422);
        const missing = () => send({code:"not_found", message:"找不到模拟案件或材料，请重新开始。"},404);
        if (path === "/api/v1/info") return send(info);
        if (path === "/api/v1/sample-photo") {
          res.setHeader("Content-Type", "image/jpeg");
          res.end(read("../../DESIGN/ui/leaseline/png/ll-demo-movein-floor.jpg"));
          return;
        }
        let raw = "";
        for await (const chunk of req) {
          raw += chunk;
          if (raw.length > 64000) return invalid();
        }
        let data;
        try { data = JSON.parse(raw || "{}"); } catch { return invalid(); }
        if (!data || typeof data !== "object") return invalid();
        const [resource, caseId, op, token, action] = path.slice("/api/v1/".length).split("/");
        if (resource === "reviews" && req.method === "POST") {
          if(data.inventory){
            const sample=itemSamples[data.inventory];
            if(!sample || sample.text!==data.text) return invalid();
            const entry=sampleCase(sample);
            cases.set(entry.review.caseId,entry);
            return send(entry,201);
          }
          const sample = Object.values(samples).find(s => s.text === data.text);
          if (!sample) return invalid();
          const review = { ...sample.expected, caseId: id() };
          const entry: Case = { review, claims, source: "fixture", snapshot: {
            ...snapshots.v1, caseId: review.caseId, clauseRef: review.clauseRef,
            rangeFen: null, reconVersion: null, confirmedVersion: null, nextAction: "recalculate",
          }};
          entry.snapshot.progressRev = 1;
          if (sample === samples.conflict) {
            entry.snapshot.agent = { ...structuredClone(conflict.agent), runId: id(),
              guidance: data.goal?.trim() ? structuredClone(guidance) : null };
          }
          cases.set(review.caseId, entry);
          return send(entry, 201);
        }
        const entry = cases.get(caseId);
        if (resource !== "cases" || !entry) return missing();
        const s = entry.snapshot;
        if (!op && req.method === "GET") return send(entry);
        if (op === "downloads" || action === "export") {
          const packet = (op === "downloads" ? releases : packets).get(token);
          if (!packet || packet.caseId !== caseId) return missing();
          if (packet.inputRev !== s.inputRev || packet.reconVersion !== s.confirmedVersion) return stale();
          if (op === "downloads") {
            res.writeHead(200, { "Content-Type": "text/plain; charset=utf-8" });
            res.end(packet.body);
            return;
          }
          if (!data.facts || !data.amount || !data.purpose) return invalid();
          releases.set(packet.packetId, packet);
          return send({downloadId: packet.packetId});
        }
        if (req.method !== "POST") return invalid();
        if ((op === "agent" && token === "actions") || (op==="evidence" && entry.inventory)) {
          const key = JSON.stringify([caseId,data.requestId]);
          const body = JSON.stringify(data);
          if (receipts.has(key)) {
            return receipts.get(key) === body ? send(entry) :
              send({code:"request_conflict",message:"此请求号已用于其他操作。"},409);
          }
          if (op==="evidence" || data.action==="select_focus"){
            if(!itemChange(entry,data))return stale();
          } else if (!replay(entry,data)) return stale();
          receipts.set(key,body);
          return send(entry);
        }
        if (data.inputRev !== s.inputRev) return stale();
        if (op === "calculate" && entry.review.depositFen !== null) {
          s.rangeFen = entry.review.depositFen === 650000 ? [450000,530000] : [...snapshots.v1.rangeFen];
          if(entry.inventory){
            const total=(support:string)=>entry.claims.filter(c=>c.support===support).reduce((n,c)=>n+c.amountFen,0);
            const high=Math.max(0,entry.review.depositFen-total("full"));
            s.rangeFen=[Math.max(0,high-total("partial")),high];
          }
          if (s.reconVersion !== s.inputRev && s.agent) {
            s.agent.status = "waiting_user";
            s.agent.reasonCode = "confirm_calculation";
            s.agent.todos = [{id:"confirm-"+s.inputRev,kind:"confirm_calculation",
              message:"请核对本版扣款和参考区间。",blocks:["assemble","export"],options:[]}];
          }
          s.reconVersion = s.inputRev;
          s.nextAction = s.confirmedVersion ? "assemble" : "confirm";
        } else if (op === "confirm" && s.reconVersion && data.reconVersion === s.reconVersion) {
          s.confirmedVersion = s.reconVersion;
          s.nextAction = "assemble";
          if (s.agent) {
            s.agent.status = "completed";
            s.agent.reasonCode = "calculation_confirmed";
            s.agent.todos = [];
          }
        } else if (op === "evidence" && s.reconVersion && s.evidenceVersion === 1 && data.sourceChecked) {
          Object.assign(s, snapshots.pending, { caseId, inputRev:s.inputRev+1, clauseRef: entry.review.clauseRef });
          if (s.agent) {
            s.agent.status = "ready";
            s.agent.reasonCode = "evidence_changed";
            if (s.agent.guidance) s.agent.guidance.status = "outdated";
            s.agent.todos = [{id:"calc-"+s.inputRev,kind:"recalculate",message:"依据已更新，请按新存证重算。",
              blocks:["assemble","export"],options:[]}];
            if (s.handoff) s.handoff.outdated = true;
          }
        } else if (op === "packets" && s.confirmedVersion && data.reconVersion === s.confirmedVersion) {
          const packet: Schema["Packet"] = {
            packetId: id(), caseId, inputRev:s.inputRev, reconVersion:s.confirmedVersion,
            channel: "人民调解", body: [
              "前端模拟材料 v" + s.confirmedVersion, entry.review.depositRef, s.clauseRef,
              "参考返还区间 " + s.rangeFen?.map(fen => fen / 100).join(" 至 ") + " 元",
              s.evidenceRefs.join("、") || (entry.inventory?"尚未补证":"未补录旧照"),
            ].join("\n"),
          };
          packets.set(packet.packetId, packet);
          return send(packet, 201);
        } else return invalid();
        s.progressRev++;
        return send(entry);
      });
    },
  };
}
