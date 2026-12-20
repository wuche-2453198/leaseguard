import { lazy, Suspense, useEffect, useRef, useState, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { Check, CircleAlert, ExternalLink, RotateCcw, Users } from "lucide-react";
import { ApiError, examples, json, type Case, type Info, type Step, type Task } from "./shared";
import AdvisorWorkbench from "./advisor/AdvisorWorkbench";
import AgentPanel from "./AgentPanel";
import Entry from "./Entry";
import Progress from "./Progress";
import { Button } from "./components/ui/button";
import "./index.css";

// Resolve only the active module in development. A sibling can be mid-refactor.
const pages = import.meta.glob(["./*/*.tsx", "!./advisor/*.tsx"]);
const Review = lazy(pages["./review/Review.tsx"] as () => Promise<typeof import("./review/Review")>);
const Ledger = lazy(pages["./ledger/Ledger.tsx"] as () => Promise<typeof import("./ledger/Ledger")>);
const Materials = lazy(pages["./materials/Materials.tsx"] as () => Promise<typeof import("./materials/Materials")>);
const mock = import.meta.env.MODE === "mock";
const steps = { a: "合同审查", b: "押金核算", c: "争议材料" };
const hints = { a: "看原句与风险", b: "逐项核对扣款", c: "确认并导出" };
const params = new URLSearchParams(location.search);
const initialId = params.get("case");
// 每个浏览器会话只首次展示进入界面；深链接（?case=）直接进工作区。
const skipEntry = !!initialId || sessionStorage.getItem("lg-entered") === "1";

function App() {
  const [info, setInfo] = useState<Info>();
  const [step, setStep] = useState<Step>("a");
  const [current, setCurrent] = useState<Case>();
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [blocked, setBlocked] = useState(false);
  const [phase, setPhase] = useState<"entry" | "leaving" | "done">(skipEntry ? "done" : "entry");
  const [curtain, setCurtain] = useState<"" | "on" | "out">("");
  const timers = useRef<number[]>([]);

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

  useEffect(() => () => timers.current.forEach(clearTimeout), []);

  const all = info?.mode === "all";
  const workspace = current && { current, setCase: setCurrent, run };
  const modeLabel = !info ? "连接中" : mock ? "前端独立开发 · 模拟接口" : all ? "全流程联调" : info.mode.toUpperCase() + " · 独立开发";

  const remember = (ms: number, fn: () => void) => {
    timers.current.push(window.setTimeout(fn, ms));
  };
  const enter = () => {
    if (phase !== "entry") return;
    setPhase("leaving");
    setCurtain("on");
    remember(560, () => {
      sessionStorage.setItem("lg-entered", "1");
      setPhase("done");
      window.scrollTo(0, 0);
    });
    remember(1000, () => setCurtain("out"));
    remember(1600, () => setCurtain(""));
  };
  const replay = () => {
    timers.current.forEach(clearTimeout);
    timers.current = [];
    setCurtain("");
    setPhase("entry");
    window.scrollTo(0, 0);
  };

  const agentNode: ReactNode = workspace && s?.agent
    ? <AgentPanel key={s.agent.runId} {...workspace} />
    : undefined;

  const curtainEl = (
    <div className={"curtain " + curtain} data-testid="entry-curtain" aria-hidden="true">
      <div className="curtain-inner">
        <span className="mark">守</span>
        <b>租安 LeaseGuard</b>
        <div className="bar"><i /></div>
        <small>正在进入案件工作台…</small>
      </div>
    </div>
  );

  if (phase === "entry") {
    return (
      <>
        <Entry label={modeLabel} leaving={false} onEnter={enter} />
        {curtainEl}
      </>
    );
  }

  return (
    <>
      <div className="workspace">
        <aside className="sidebar" aria-label="案件侧栏">
          <div className="sb-brand">
            <span className="mark">守</span>
            <div>
              <b>租安 LeaseGuard</b>
              <small>文档审阅台</small>
            </div>
          </div>

          {all && (
            <>
              <div className="sb-label">案件流程</div>
              <nav className="sb-nav" aria-label="案件流程">
                {(Object.keys(steps) as Step[]).map((key, i) => {
                  const active = key === step;
                  const done = current ? active || key === "a" || (key === "b" && s?.confirmedVersion != null) : false;
                  return (
                    <button
                      key={key}
                      type="button"
                      className={"sb-step" + (active ? " on" : "")}
                      aria-current={active ? "step" : undefined}
                      disabled={busy || blocked || (key !== "a" && !current)}
                      onClick={() => { setStep(key); setError(""); }}
                    >
                      <span className="num">{done && !active ? <Check className="size-3.5" aria-hidden="true" /> : "0" + (i + 1)}</span>
                      <span>
                        <b>{steps[key]}</b>
                        <small>{hints[key]}</small>
                      </span>
                    </button>
                  );
                })}
              </nav>
            </>
          )}

          <div className="sb-label">当前案件</div>
          {current ? (
            <Progress current={current} url={url} />
          ) : (
            <p className="px-2 text-[11px] leading-5 text-muted-foreground">尚未选择案件。进入后从样例开始。</p>
          )}

          <div className="sb-foot">
            <a href="?advisor=1"><Users className="size-3.5" aria-hidden="true" /> 人工复核工作台</a>
            <button type="button" onClick={replay}><RotateCcw className="size-3.5" aria-hidden="true" /> 重播进入动画</button>
            <a href={mock ? "/openapi.json" : "/docs"} target="_blank" rel="noreferrer">
              <ExternalLink className="size-3.5" aria-hidden="true" /> 接口文档
            </a>
          </div>
        </aside>

        <div className="ws-main">
          <div className="ws-top">
            <div className="crumb">案件 <span aria-hidden="true">/</span> <b>{steps[step]}</b></div>
            <span className="pill"><i aria-hidden="true" /> 合成数据 · 未对外分享</span>
            <span className="pill">{modeLabel}</span>
            <div className="grow" />
            <button type="button" className="linkbtn" onClick={replay}>返回入口页</button>
          </div>

          <div className="ws-body">
            {mock && (
              <p className="mb-4 rounded-xl border border-dashed border-border bg-card/60 px-3.5 py-2.5 text-xs leading-6 text-muted-foreground">
                当前仅模拟内置合同和材料下载。请选择样例，修改任意文本请切换到全流程联调。
              </p>
            )}

            {error && (
              <div className="mb-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900" role="alert">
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
            {!info && !error && <p className="py-10 text-center text-sm text-muted-foreground">正在连接本机服务…</p>}

            {info && info.seeds.length > 0 && (
              <section className="mb-4 rounded-xl border border-border bg-card/70 p-3.5">
                <p className="mb-2 text-[10.5px] font-medium uppercase tracking-[0.1em] text-muted-foreground">载入上游样例</p>
                <div className="flex flex-wrap gap-2">
                  {info.seeds.map(name => (
                    <button
                      key={name}
                      type="button"
                      className="chip"
                      disabled={busy}
                      onClick={() => run(async () => {
                        setCurrent(await json<Case>("/samples/" + name, {}));
                        setBlocked(false);
                      })}
                    >
                      {examples[name] ?? name}
                    </button>
                  ))}
                </div>
              </section>
            )}

            {info && (
              <fieldset disabled={busy || blocked} aria-busy={busy} className="min-w-0 border-0 p-0">
                <Suspense fallback={<p className="py-10 text-center text-sm text-muted-foreground">正在载入模块…</p>}>
                  {step === "a" && (
                    <Review info={info} run={run} current={current} setCase={setCurrent} text={draft} setText={setDraft} agent={agentNode} />
                  )}
                  {step !== "a" && !workspace && (
                    <section className="rounded-xl border border-border bg-card px-6 py-14 text-center">
                      <span className="font-mono text-xs tracking-wider text-primary">{step.toUpperCase()} / {steps[step]}</span>
                      <h2 className="mt-2 text-xl font-semibold">选择样例，新建独立案件</h2>
                      <p className="mt-2 text-sm text-muted-foreground">每次选择都会生成新的案件编号。复制案件链接即可在本机继续测试。</p>
                    </section>
                  )}
                  {workspace && step === "b" && <Ledger key={s?.caseId} {...workspace} agent={agentNode} />}
                  {workspace && step === "c" && <Materials key={s?.caseId} {...workspace} agent={agentNode} />}
                </Suspense>
                {all && s && step !== "c" && (
                  <div className="mt-6 flex justify-end">
                    <Button
                      className="h-11 rounded-xl px-5"
                      onClick={() => { setStep(step === "a" ? "b" : "c"); setError(""); }}
                      disabled={step === "b" && s.nextAction !== "assemble"}
                    >
                      {step === "a" ? "前往押金核算" : "前往争议材料"} →
                    </Button>
                  </div>
                )}
              </fieldset>
            )}

            <footer className="mt-12 border-t border-border/70 pt-4 text-[10.5px] leading-6 text-muted-foreground">
              租安 LeaseGuard · 第三阶段原型 · 合成案例仅供信息整理与风险提示，不构成法律意见。
            </footer>
          </div>
        </div>
      </div>

      {phase === "leaving" && <Entry label={modeLabel} leaving onEnter={enter} />}
      {curtainEl}
    </>
  );
}

function Root() {
  return params.get("advisor") === "1" ? <AdvisorWorkbench /> : <App />;
}

createRoot(document.getElementById("root")!).render(<Root />);
