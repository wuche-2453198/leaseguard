import { lazy, Suspense, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { ApiError, examples, json, type Case, type Info, type Step, type Task } from "./shared";
import AgentPanel from "./AgentPanel";
import Progress from "./Progress";
import AdvisorWorkbench from "./advisor/AdvisorWorkbench";
import "./index.css";

// Resolve only the active module in development. A sibling can be mid-refactor.
const pages = import.meta.glob(["./*/*.tsx", "!./advisor/*.tsx"]);
const Review = lazy(pages["./review/Review.tsx"] as () => Promise<typeof import("./review/Review")>);
const Ledger = lazy(pages["./ledger/Ledger.tsx"] as () => Promise<typeof import("./ledger/Ledger")>);
const Materials = lazy(pages["./materials/Materials.tsx"] as () => Promise<typeof import("./materials/Materials")>);
const mock = import.meta.env.MODE === "mock";
const steps = { a: "合同审查", b: "押金核算", c: "争议材料" };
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
  return <>
    <header><div className="frame bar">
      <a href="/" className="brand">
        <svg viewBox="0 0 96 112" width="28" height="34" aria-hidden="true">
          <path fill="currentColor" fillRule="evenodd" d="M33 6H57V33Q57 40 64 40H76V61C76 77 65 89 48 103C31 89 20 77 20 61V19Q20 6 33 6Z M63 6L76 34H63Z M27 58L44 75L68 49L74 55L44 87L21 64Z"/>
        </svg>租安 <span>LeaseGuard</span>
      </a>
      <span className="mode">{!info ? "连接中" : mock ? "前端独立开发 · 模拟接口" : all ? "全流程联调" : info.mode.toUpperCase() + " · 独立开发"}</span>
      <a href="?advisor=1">顾问工作台 ↗</a>
      <a href={mock ? "/openapi.json" : "/docs"} target="_blank" rel="noreferrer">接口文档 ↗</a>
    </div></header>
    <main className="frame">
      <div className="bar title">
        <h1>案件工作台</h1>
        <small>仅供本机测试，请勿输入真实合同或个人信息。</small>
      </div>
      {mock && <p>当前仅模拟内置合同和材料下载。请选择样例，修改任意文本请切换到全流程联调。</p>}
      {info && info.seeds.length > 0 && <section className="seeds">
        <strong>载入上游样例</strong>
        {info.seeds.map(name => <button className="soft" key={name} disabled={busy} onClick={() => run(async () => {
          setCurrent(await json<Case>("/samples/" + name, {}));
          setBlocked(false);
        })}>{examples[name] ?? name}</button>)}
      </section>}
      {all && <nav aria-label="办理步骤">
        {(Object.keys(steps) as Step[]).map((key, i) =>
          <button key={key} aria-current={key === step ? "step" : undefined}
            disabled={busy || blocked || (key !== "a" && !current)}
            onClick={() => { setStep(key); setError(""); }}>
            <b>0{i + 1}</b>{steps[key]}
          </button>)}
      </nav>}
      {current && <Progress current={current} url={url}/>}
      {error && (
        <div className="error" role="alert">
          <span>{error}</span>{" "}
          <a href={s ? url : "/"}>{s ? "重新读取案件" : "重新开始"}</a>
          {blocked && (
            <p className="mt-1 text-sm">
              旧操作已停用。下一步：点上方链接载入最新案件，再重新组装、核对并下载。
            </p>
          )}
        </div>
      )}
      {!info && !error && <p>正在连接本机服务…</p>}
      {info && <fieldset disabled={busy || blocked} aria-busy={busy}>
        {workspace && s?.agent && <AgentPanel key={s.agent.runId} {...workspace}/>}
        <Suspense fallback={<p>正在载入模块…</p>}>
          {step === "a" && <Review info={info} run={run} current={current} setCase={setCurrent} text={draft} setText={setDraft}/>}
          {step !== "a" && !workspace && <section className="empty">
            <span className="kicker">{step.toUpperCase()} / {steps[step]}</span>
            <h2>选择上方样例，新建独立案件</h2>
            <p>每次选择都会生成新的案件编号。复制案件链接即可在本机继续测试。</p>
          </section>}
          {workspace && step === "b" && <Ledger key={s?.caseId} {...workspace}/>}
          {workspace && step === "c" && <Materials key={s?.caseId} {...workspace}/>}
        </Suspense>
        {all && s && step !== "c" && <div className="next">
          <button onClick={() => { setStep(step === "a" ? "b" : "c"); setError(""); }}
            disabled={step === "b" && s.nextAction !== "assemble"}>
            {step === "a" ? "前往押金核算" : "前往争议材料"} →
          </button>
        </div>}
      </fieldset>}
      <footer>租安 LeaseGuard · 第三阶段原型　 /　 合成案例仅供信息整理与风险提示</footer>
    </main>
  </>;
}

createRoot(document.getElementById("root")!).render(
  params.get("advisor") === "1" ? <AdvisorWorkbench/> : <App/>
);
