import { lazy, Suspense, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Check, CircleAlert, ClipboardCheck, FileText, ReceiptText, Users } from "lucide-react";
import { ApiError, examples, json, type Case, type Info, type Step, type Task } from "./shared";
import AppHeader from "./AppHeader";
import AgentPanel from "./AgentPanel";
import Progress from "./Progress";
import AdvisorWorkbench from "./advisor/AdvisorWorkbench";
import { Button } from "./components/ui/button";
import "./index.css";

// Resolve only the active module in development. A sibling can be mid-refactor.
const pages = import.meta.glob(["./*/*.tsx", "!./advisor/*.tsx"]);
const Review = lazy(pages["./review/Review.tsx"] as () => Promise<typeof import("./review/Review")>);
const Ledger = lazy(pages["./ledger/Ledger.tsx"] as () => Promise<typeof import("./ledger/Ledger")>);
const Materials = lazy(pages["./materials/Materials.tsx"] as () => Promise<typeof import("./materials/Materials")>);
const mock = import.meta.env.MODE === "mock";
const steps = { a: "合同审查", b: "押金核算", c: "争议材料" };
const hints = { a: "读合同 · 定位押金与条款", b: "核扣款 · 估算应退区间", c: "确认并导出材料" };
const stepIcons = { a: FileText, b: ReceiptText, c: ClipboardCheck };
const params = new URLSearchParams(location.search);
const initialId = params.get("case");

function App() {
  const [info, setInfo] = useState<Info>();
  const [step, setStep] = useState<Step>("a");
  const [current, setCurrent] = useState<Case>();
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [blocked, setBlocked] = useState(false);

  const run: Task = async job => {
    setBusy(true);
    setError("");
    try {
      await job();
    } catch (e) {
      if (e instanceof ApiError && ["stale", "integrity", "unconfirmed", "not_withdrawable", "invalid_option", "request_conflict"].includes(e.code)) setBlocked(true);
      setError(e instanceof ApiError ? e.message : "无法读取服务，请确认后端运行后再刷新。");
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    run(async () => {
      const data = await json<Info>("/info");
      setInfo(data);
      if (!initialId) setDraft(data.examples.base ?? "");
      setStep(data.mode === "all" ? "a" : data.mode);
      if (initialId) {
        const saved = await json<Case>("/cases/" + encodeURIComponent(initialId));
        setCurrent(saved);
        if (data.mode === "all") {
          const selected = params.get("step");
          setStep(selected === "a" || selected === "c" || selected === "b" ? selected : "b");
        }
      }
    });
  }, []);
  const s = current?.snapshot;
  const url = s ? "?case=" + s.caseId + "&step=" + step : "";
  useEffect(() => {
    if (url) history.replaceState(null, "", url);
  }, [url]);

  const all = info?.mode === "all";
  const workspace = current && { current, setCase: setCurrent, run };
  const modeLabel = !info ? "连接中" : mock ? "前端独立开发 · 模拟接口" : all ? "全流程联调" : info.mode.toUpperCase() + " · 独立开发";

  return (
    <>
      <AppHeader subtitle="租房合同风险审查与押金维权 agent">
        <span className="hidden h-7 items-center rounded-full border bg-card px-3 text-xs text-muted-foreground sm:inline-flex">
          {modeLabel}
        </span>
        <a href="?advisor=1" className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap text-muted-foreground underline-offset-4 hover:text-foreground hover:underline">
          <Users className="size-4" aria-hidden="true" />
          顾问工作台
        </a>
        <a href={mock ? "/openapi.json" : "/docs"} target="_blank" rel="noreferrer" className="shrink-0 whitespace-nowrap text-muted-foreground underline-offset-4 hover:text-foreground hover:underline">
          接口文档
        </a>
      </AppHeader>

      <main className="mx-auto w-full max-w-[1120px] px-5 pb-16 pt-8 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight sm:text-[28px]">案件工作台</h1>
            <p className="mt-1.5 text-sm text-muted-foreground">仅供本机测试，请勿输入真实合同或个人信息。</p>
          </div>
        </div>

        {mock && (
          <p className="mt-4 rounded-2xl border border-dashed bg-card/60 px-4 py-2.5 text-xs leading-6 text-muted-foreground">
            当前仅模拟内置合同和材料下载。请选择样例，修改任意文本请切换到全流程联调。
          </p>
        )}

        {info && info.seeds.length > 0 && (
          <section className="mt-5 rounded-2xl border bg-card/70 p-4">
            <p className="mb-2.5 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">载入上游样例</p>
            <div className="flex flex-wrap gap-2">
              {info.seeds.map(name => (
                <Button
                  key={name}
                  variant="outline"
                  size="sm"
                  className="h-9 rounded-full px-3.5 text-[13px]"
                  disabled={busy}
                  onClick={() => run(async () => {
                    setCurrent(await json<Case>("/samples/" + name, {}));
                    setBlocked(false);
                  })}
                >
                  {examples[name] ?? name}
                </Button>
              ))}
            </div>
          </section>
        )}

        {all && (
          <nav aria-label="办理步骤" className="mt-6 grid gap-2 sm:grid-cols-3">
            {(Object.keys(steps) as Step[]).map((key, i) => {
              const active = key === step;
              const done = key === "a" ? !!current : key === "b" ? s?.confirmedVersion != null : false;
              const Icon = stepIcons[key];
              return (
                <button
                  key={key}
                  type="button"
                  aria-current={active ? "step" : undefined}
                  disabled={busy || blocked || (key !== "a" && !current)}
                  onClick={() => { setStep(key); setError(""); }}
                  className={[
                    "group flex items-center gap-3 rounded-2xl border px-4 py-3 text-left transition-colors",
                    active
                      ? "border-primary/70 bg-accent shadow-[inset_0_0_0_1px_rgba(31,111,92,0.12)]"
                      : "border-border bg-card hover:border-primary/40",
                    "disabled:cursor-not-allowed disabled:opacity-50",
                  ].join(" ")}
                >
                  <span
                    className={[
                      "flex size-9 shrink-0 items-center justify-center rounded-xl text-xs font-semibold transition-colors",
                      active ? "bg-primary text-primary-foreground" : done ? "bg-primary/12 text-primary" : "bg-muted text-muted-foreground",
                    ].join(" ")}
                  >
                    {done && !active ? <Check className="size-4" aria-hidden="true" /> : <Icon className="size-4" aria-hidden="true" />}
                  </span>
                  <span className="flex min-w-0 flex-col">
                    <span className={["text-sm font-semibold", active ? "text-accent-foreground" : "text-foreground"].join(" ")}>
                      <span className="mr-1.5 font-mono text-[11px] font-medium text-muted-foreground">0{i + 1}</span>
                      {steps[key]}
                    </span>
                    <span className="truncate text-[11px] text-muted-foreground">{hints[key]}</span>
                  </span>
                </button>
              );
            })}
          </nav>
        )}

        {current && <div className="mt-4"><Progress current={current} url={url} /></div>}

        {error && (
          <div className="mt-4 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900" role="alert">
            <div className="flex flex-wrap items-center gap-2">
              <CircleAlert className="size-4 shrink-0" aria-hidden="true" />
              <span>{error}</span>{" "}
              <a href={s ? url : "/"} className="font-medium underline underline-offset-4">
                {s ? "重新读取案件" : "重新开始"}
              </a>
            </div>
            {blocked && (
              <p className="mt-1.5 text-sm text-red-800/90">
                旧操作已停用。下一步：点上方链接载入最新案件，再重新组装、核对并下载。
              </p>
            )}
          </div>
        )}
        {!info && !error && <p className="mt-6 text-sm text-muted-foreground">正在连接本机服务…</p>}

        {info && (
          <fieldset disabled={busy || blocked} aria-busy={busy} className="mt-5 min-w-0 border-0 p-0">
            {workspace && s?.agent && (
              <div className="mb-4">
                <AgentPanel key={s.agent.runId} {...workspace} />
              </div>
            )}
            <Suspense fallback={<p className="py-10 text-center text-sm text-muted-foreground">正在载入模块…</p>}>
              {step === "a" && <Review info={info} run={run} current={current} setCase={setCurrent} text={draft} setText={setDraft} />}
              {step !== "a" && !workspace && (
                <section className="rounded-2xl border bg-card px-6 py-14 text-center">
                  <span className="font-mono text-xs tracking-wider text-primary">{step.toUpperCase()} / {steps[step]}</span>
                  <h2 className="mt-2 text-xl font-semibold">选择上方样例，新建独立案件</h2>
                  <p className="mt-2 text-sm text-muted-foreground">每次选择都会生成新的案件编号。复制案件链接即可在本机继续测试。</p>
                </section>
              )}
              {workspace && step === "b" && <Ledger key={s?.caseId} {...workspace} />}
              {workspace && step === "c" && <Materials key={s?.caseId} {...workspace} />}
            </Suspense>
            {all && s && step !== "c" && (
              <div className="mt-6 flex justify-end">
                <Button
                  className="h-11 px-5"
                  onClick={() => { setStep(step === "a" ? "b" : "c"); setError(""); }}
                  disabled={step === "b" && s.nextAction !== "assemble"}
                >
                  {step === "a" ? "前往押金核算" : "前往争议材料"} →
                </Button>
              </div>
            )}
          </fieldset>
        )}

        <footer className="mt-14 border-t border-border/70 pt-5 text-xs leading-6 text-muted-foreground">
          租安 LeaseGuard · 第三阶段原型 · 合成案例仅供信息整理与风险提示，不构成法律意见。
        </footer>
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  params.get("advisor") === "1" ? <AdvisorWorkbench/> : <App/>
);
