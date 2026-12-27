import { useEffect, useState } from 'react'
import { AlertCircle, ArrowRight, CheckCircle2, ChevronUp, LoaderCircle, ScanText, ShieldCheck } from 'lucide-react'
import type { RiskScan } from '../api'
import { Button, Checkbox, ConfirmCheck } from '../components/ui'

const reasons: Record<string, string> = {
  low_confidence: '请先核对标记页面并保存修正。',
  screened: '未找到可安全发送的条文，请人工核对。',
  over_limit: '条文超过 180 段或 12000 字，请分段审查。',
  unconfigured: '模型服务尚未配置，请检查 API 服务端的模型设置。',
  unavailable: '暂时无法连接模型服务。',
  timeout: '模型服务响应超时。',
  invalid: '本次模型答复未通过格式、引文或复核校验。',
}

const providerLabels: Record<RiskScan['provider'], string> = {
  none: '当前配置的模型服务',
  tongji: '同济大学模型服务',
  deepseek: 'DeepSeek 开放平台',
}

export function RiskScanPanel({ scan, disabled, dirty, working, locked, added, onScan }: {
  scan: RiskScan | null | undefined
  disabled: boolean
  dirty: boolean
  working: boolean
  locked: string
  added: number
  onScan: (ids: number[]) => Promise<void>
}) {
  const [expanded, setExpanded] = useState(false)
  const [excluded, setExcluded] = useState<number[]>([])
  const selected = scan?.passages.filter(p => !excluded.includes(p.id)).map(p => p.id) ?? []
  const hints = scan?.hints.filter(h => selected.includes(h.ref)) ?? []
  const [consent, setConsent] = useState(false)
  const [elapsed, setElapsed] = useState(0)
  useEffect(() => {
    if (!working) return
    const start = Date.now()
    const timer = window.setInterval(() => setElapsed(Math.floor((Date.now() - start) / 1000)), 1000)
    return () => window.clearInterval(timer)
  }, [working])
  useEffect(() => {
    if (dirty || working || locked) setConsent(false)
    if (working || locked) setExpanded(false)
  }, [dirty, working, locked])

  const state = working ? 'running' : scan?.status === 'done' ? 'done' : locked ? 'locked' : scan?.status ?? 'blocked'
  const canScan = scan?.previewDigest && !locked && !working && (scan.status === 'ready' || scan.retry)
  const recipient = providerLabels[scan?.provider ?? 'none']
  const endpoint = scan?.baseUrl.replace(/^https?:\/\//, '').replace(/\/.*$/, '')
  const providerDetail = scan?.provider === 'none'
    ? recipient
    : `${recipient}（${endpoint || '服务端配置'}${scan?.model ? `，模型 ${scan.model}` : ''}）`
  const skipped = [
    scan?.excludedSentences ? `本地过滤 ${scan.excludedSentences} 句。` : '',
    scan?.skipped ? `${scan.skipped} 段未发送，请人工核对。` : '',
  ].join('')
  const Icon = working ? LoaderCircle : state === 'done' ? CheckCircle2
    : state === 'ready' ? ScanText : AlertCircle
  const title = working ? '大模型正在审查合同' : state === 'done' ? '大模型审查完成'
    : state === 'ready' ? '大模型风险审查' : state === 'fallback' ? '模型审查未完成，已保留规则结果' : '仅有本地规则结果'
  const description = working ? '正在分析条文并核对风险依据，完成后清单会自动更新。'
    : state === 'done' && scan ? `审查 ${scan.reviewed} 段，模型新增 ${added} 项，与规则合并 ${scan.accepted - added} 项。${scan.rejected ? `另有 ${scan.rejected} 项未采纳。` : ''}${skipped}`
    : locked || (dirty ? '请先保存原文修改，再开始模型审查。'
    : state === 'ready' ? `已在本地脱敏，尚未发送。模型将独立找出风险并复核，规则仅作补充。${skipped}${expanded ? '' : '也可以不使用模型，直接确认下方的本地规则结果继续。'}`
    : scan ? reasons[scan.reason] : '当前接口未提供模型审查，请检查 API 版本或重新上传合同。')
  return <section className={`risk-scan scan-${state}`} aria-label="大模型风险审查">
    <div className="scan-head">
      <span className="scan-symbol"><Icon size={23} aria-hidden="true" /></span>
      <div className="scan-copy" role="status">
        <strong>{title}</strong>
        <p>{description}</p>
      </div>
      {working && <span className="scan-clock">{elapsed} 秒</span>}
      {canScan && <Button className="scan-trigger" variant={expanded ? 'secondary' : 'primary'}
        aria-controls="scan-preview" aria-expanded={expanded} disabled={disabled || dirty}
        onClick={() => { setExpanded(!expanded); setConsent(false); setElapsed(0) }}>
        {expanded ? <>收起预览 <ChevronUp size={16} /></> :
          <>{scan.retry ? '重试模型审查' : '预览并授权模型审查'} <ArrowRight size={16} /></>}
      </Button>}
    </div>
    {working && <div className="scan-track" aria-hidden="true"><span /></div>}
    {expanded && canScan && <div id="scan-preview" className="scan-preview">
      <div className="scan-privacy"><ShieldCheck size={17} />脱敏预览 · 已选 {selected.length} / {scan.passages.length} 段</div>
      <p>请逐段检查姓名、地址等信息，取消勾选仍含隐私的片段。金额和日期已尽量用编号代替，自动识别可能遗漏。</p>
      <div className="scan-excerpts" tabIndex={0} aria-label="选择要发送的脱敏条文">
        {scan.passages.map(p => <div key={p.id}>
          <div className="scan-choice">
            <Checkbox
              checked={selected.includes(p.id)}
              disabled={disabled}
              ariaLabel={`发送片段 ${p.id}`}
              onChange={(checked) => {
                setConsent(false)
                setExcluded(checked ? excluded.filter(id => id !== p.id) : [...excluded, p.id])
              }}
            />
            <span className={selected.includes(p.id) ? '' : 'is-excluded'}><small>第 {p.page} 页 · 片段 {p.id}</small>{p.text}</span>
          </div>
        </div>)}
        {hints.length > 0 && <div>
          <small>复核时还会发送以下规则标题</small>
          {hints.map(h => <div key={h.id}>片段 {h.ref} · {h.title}</div>)}
        </div>}
      </div>
      <p className="disclosure">接收方为{providerDetail}。本次风险审查最多请求两次，发送所选文本，复核时附模型初稿和上列规则提示。原文件、账号及案件号不发送。外部服务的数据留存情况未核实，已发出的内容无法撤回。</p>
      <div className="scan-consent">
        <ConfirmCheck checked={consent} disabled={disabled || dirty || !selected.length} onChange={setConsent}>
          我有权处理所选条文，已检查脱敏结果，同意仅为本次审查发送。
        </ConfirmCheck>
        <Button disabled={!selected.length || !consent || disabled || dirty} onClick={() => { setConsent(false); setExpanded(false); void onScan(selected) }}>
          开始模型风险审查
        </Button>
      </div>
    </div>}
    {state === 'done' && scan && scan.disputes.length > 0 && <div className="scan-disputes">
      <strong>有 {scan.disputes.length} 项分歧，请核对原文</strong>
      <p>以下规则提示未计入风险清单和修订函。</p>
      {scan.disputes.map((d, i) => <article key={i}>
        <strong>第 {d.page} 页 · {d.ruleId} · {d.title}</strong>
        <blockquote>{d.quote}</blockquote><p>模型认为，{d.reason}</p>
      </article>)}
    </div>}
  </section>
}
