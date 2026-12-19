/** Development-only UI scenarios. These in-memory results are never used in all mode. */
import { readFileSync } from "node:fs";
import { randomUUID } from "node:crypto";
import type { Plugin } from "vite";
import type { Case, Info, Schema } from "./src/shared";

const read = (path: string) => readFileSync(new URL(path, import.meta.url));
const id = () => randomUUID().replaceAll("-", "");

export function mockApi(): Plugin {
  const samples: Record<string, { text: string; expected: Schema["Review"] }> =
    JSON.parse(read("../contracts/review.json").toString());
  const { claims, cases: snapshots } = JSON.parse(read("../contracts/snapshots.json").toString());
  const cases = new Map<string, Case>();
  const packets = new Map<string, Schema["Packet"]>();
  const releases = new Map<string, Schema["Packet"]>();
  const info: Info = { mode: "all", seeds: [],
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
          const sample = Object.values(samples).find(s => s.text === data.text);
          if (!sample) return invalid();
          const review = { ...sample.expected, caseId: id() };
          const entry: Case = { review, claims, source: "fixture", snapshot: {
            ...snapshots.v1, caseId: review.caseId, clauseRef: review.clauseRef,
            rangeFen: null, reconVersion: null, confirmedVersion: null, nextAction: "recalculate",
          }};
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
        if (data.inputRev !== s.inputRev) return stale();
        if (op === "calculate" && entry.review.depositFen !== null) {
          s.rangeFen = entry.review.depositFen === 650000 ? [450000,530000] : [...snapshots.v1.rangeFen];
          s.reconVersion = s.inputRev;
          s.nextAction = s.confirmedVersion ? "assemble" : "confirm";
        } else if (op === "confirm" && s.reconVersion && data.reconVersion === s.reconVersion) {
          s.confirmedVersion = s.reconVersion;
          s.nextAction = "assemble";
        } else if (op === "evidence" && s.reconVersion === 1 && data.sourceChecked) {
          entry.snapshot = { ...snapshots.pending, caseId, clauseRef: entry.review.clauseRef };
        } else if (op === "packets" && s.confirmedVersion && data.reconVersion === s.confirmedVersion) {
          const packet: Schema["Packet"] = {
            packetId: id(), caseId, inputRev:s.inputRev, reconVersion:s.confirmedVersion,
            channel: "人民调解", body: [
              "前端模拟材料 v" + s.confirmedVersion, entry.review.depositRef, s.clauseRef,
              "参考返还区间 " + s.rangeFen?.map(fen => fen / 100).join(" 至 ") + " 元",
              s.evidenceRefs.join("、") || "未补录旧照",
            ].join("\n"),
          };
          packets.set(packet.packetId, packet);
          return send(packet, 201);
        } else return invalid();
        return send(entry);
      });
    },
  };
}
