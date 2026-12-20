import type { components } from "./api";

export type Schema = components["schemas"];
export type Case = Schema["Case"];
export type Info = Schema["Info"];
export const itemLabel = (i: Schema["Item"]) => i.name.startsWith(i.location) ? i.name : i.location+" · "+i.name;
export type Step = Exclude<Info["mode"], "all">;
export type Task = (job: () => Promise<void>) => void;
export type Workspace = {
  current: Case;
  setCase: (next: Case) => void;
  run: Task;
};
export const money = (fen: number) => "¥" + (fen / 100).toLocaleString("zh-CN", {
  minimumFractionDigits: fen % 100 ? 2 : 0,
});
export const examples: Record<string, string> = {
  base: "标准合同", conflict: "押金冲突", changed: "变更押金", missing: "缺少押金", negative: "明确免责",
  uncertain: "责任待议", v1: "首版已确认", pending: "已补证，待重算",
  v2_wait: "新版待确认", v2: "新版已确认",
};

export class ApiError extends Error {
  constructor(public code: string, message: string) { super(message); }
}

export async function request(path: string, payload?: unknown) {
  const response = await fetch("/api/v1" + path, {
    cache: "no-store",
    ...(payload !== undefined ? {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    } : {}),
  });
  if (!response.ok) {
    const problem: Partial<Schema["Problem"]> = await response.json().catch(() => ({}));
    throw new ApiError(problem.code ?? "http", problem.message ?? "请求失败，请检查服务是否正常运行。");
  }
  return response;
}

export async function json<T>(path: string, body?: unknown): Promise<T> {
  return (await request(path, body)).json();
}
