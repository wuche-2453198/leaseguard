import { useEffect, useState } from 'react'
import { api, ApiError, type RuleVersion } from '../api'
import { Badge, Button, InfoStrip, SectionHeader } from '../components/ui'
import { fullDate } from '../lib/files'
import type { AppRole } from '../ui-types'

const statusLabel: Record<string, string> = {
  draft: '草稿',
  validated: '结构校验通过',
  regression_passed: '回归通过',
  rejected: '回归未通过',
  gray: '灰度中',
  released: '已发布',
  superseded: '历史版本',
  rolled_back: '已回滚',
}

const tone = (status: string): 'ok' | 'medium' | 'high' | 'neutral' | 'info' => {
  if (status === 'released' || status === 'regression_passed') return 'ok'
  if (status === 'rejected' || status === 'rolled_back') return 'high'
  if (status === 'gray' || status === 'validated') return 'medium'
  if (status === 'draft') return 'info'
  return 'neutral'
}

const today = (() => {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
})()

const template = `version: v0.2-demo
city: 上海
effective_date: "${today}"
required_fields: []
rules:
  - id: R-DEMO-04
    title: 测试条款
    risk_level: medium
    match:
      any_keywords: ["示例关键词"]
    why: 说明该条款为什么需要核对。
    suggestion: 给出可以协商的替代表述。
    evidence: ["沟通记录"]
    basis: 演示规则，不构成法律意见。`

const sampleSet = JSON.stringify(
  [
    { text: "合同包含示例关键词。", expected_rule_ids: ["R-DEMO-04"] },
    { text: "普通租金支付条款。", expected_rule_ids: [] },
  ],
  null,
  2,
)

export function RulesView({ role }: { role: AppRole }) {
  const [rules, setRules] = useState<RuleVersion[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [yamlText, setYamlText] = useState(template)
  const [city, setCity] = useState('上海')
  const [effectiveDate, setEffectiveDate] = useState(today)
  const [changeNote, setChangeNote] = useState('增加一条演示规则')
  const [legalBasis, setLegalBasis] = useState('仅用于原型回归验证，不构成正式法律依据')
  const [regressionSet, setRegressionSet] = useState(sampleSet)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = async (preferred?: string) => {
    try {
      const rows = await api.listRuleVersions()
      setRules(rows)
      setActiveId((current) => preferred ?? current ?? rows[0]?.id ?? null)
      setError('')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取规则版本')
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const active = rules.find((item) => item.id === activeId) ?? rules[0] ?? null

  const run = async (action: () => Promise<RuleVersion>, message: string) => {
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const updated = await action()
      setRules((rows) => [updated, ...rows.filter((item) => item.id !== updated.id)].sort((a, b) => b.version.localeCompare(a.version)))
      setActiveId(updated.id)
      setNotice(message)
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '规则操作失败')
    } finally {
      setBusy(false)
    }
  }

  const create = async () => {
    let parsed: Array<{ text: string; expected_rule_ids: string[] }>
    try {
      parsed = JSON.parse(regressionSet)
      if (!Array.isArray(parsed) || parsed.length === 0) throw new Error('回归集必须是非空数组')
    } catch (reason) {
      setError(reason instanceof Error ? `回归集 JSON 无效：${reason.message}` : '回归集 JSON 无效')
      return
    }
    setBusy(true)
    try {
      const created = await api.createRuleVersion({
        yaml_text: yamlText,
        city,
        effective_date: effectiveDate,
        change_note: changeNote,
        legal_basis: legalBasis,
        regression_set: parsed,
      })
      setRules((rows) => [created, ...rows])
      setActiveId(created.id)
      setNotice('规则草稿已保存，不影响线上版本。下一步执行结构校验。')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '创建规则草稿失败')
    } finally {
      setBusy(false)
    }
  }

  const released = rules.find((item) => item.status === 'released')

  return (
    <div className="view-stack">
      <SectionHeader
        eyebrow="运营管理 · 规则发布"
        title="规则先审批灰度，再确认全量"
        description="草稿保存在隔离版本中。结构校验、回归、灰度和发布由服务端校验角色与阶段，旧案件继续引用创建时的规则版本。"
        action={active && <div className="revision-chip"><span>当前查看</span><strong>{active.version}</strong><Badge tone={tone(active.status)}>{statusLabel[active.status] ?? active.status}</Badge></div>}
      />

      {error && <div className="form-error">{error}</div>}
      {notice && <div className="form-success">{notice}</div>}

      <div className="rules-lower">
        <section className="panel">
          <div className="panel-head"><div><span className="eyebrow">版本记录</span><h2>{rules.length} 个规则版本</h2></div><InfoStrip label="线上生效" value={released?.version ?? '无'} tone="blue" /></div>
          <div className="staff-rows">
            {rules.map((item) => (
              <button key={item.id} className={`staff-row ${active?.id === item.id ? 'active' : ''}`} onClick={() => setActiveId(item.id)}>
                <span className="staff-avatar">{item.version.slice(0, 2)}</span>
                <div><strong>{item.version}</strong><small>{item.city} · {item.effective_date} · {item.change_note}</small></div>
                <Badge tone={tone(item.status)}>{statusLabel[item.status] ?? item.status}</Badge>
              </button>
            ))}
          </div>
        </section>

        {active && (
          <section className="panel">
            <div className="panel-head"><div><span className="eyebrow">所选版本</span><h2>{active.version}</h2></div><Badge tone={tone(active.status)}>{statusLabel[active.status] ?? active.status}</Badge></div>
            <div className="meta-strip"><span>{active.city}</span><span>生效 {active.effective_date}</span><span>{active.activated_at ? `发布于 ${fullDate(active.activated_at)}` : '尚未发布'}</span></div>
            <div className="button-row">
              {role === 'operator' && active.status === 'draft' && <Button disabled={busy} onClick={() => void run(() => api.validateRuleVersion(active.id), 'YAML 结构校验通过。')}>校验结构</Button>}
              {role === 'operator' && active.status === 'validated' && <Button disabled={busy} onClick={() => void run(() => api.runRuleRegression(active.id), '标注回归已完成。')}>运行回归</Button>}
              {role === 'admin' && active.status === 'regression_passed' && <Button disabled={busy} onClick={() => void run(() => api.grayRuleVersion(active.id), '该版本已进入灰度。')}>启动灰度</Button>}
              {role === 'admin' && active.status === 'gray' && <Button disabled={busy} onClick={() => void run(() => api.releaseRuleVersion(active.id), '该版本已正式发布。')}>确认全量发布</Button>}
              {role === 'admin' && ['gray', 'released'].includes(active.status) && active.version !== 'v0.1-demo' && <Button variant="danger" disabled={busy} onClick={() => void run(() => api.rollbackRuleVersion(active.id), '该版本已回滚，上一有效版本恢复生效。')}>回滚版本</Button>}
            </div>
            {active.metrics && (
              <div className="metric-cards">
                <div><span>召回率</span><strong>{Math.round(active.metrics.recall * 100)}%</strong><small>目标不低于 90%</small></div>
                <div><span>精确率</span><strong>{Math.round(active.metrics.precision * 100)}%</strong><small>目标不低于 85%</small></div>
                <div><span>F1</span><strong>{active.metrics.f1.toFixed(2)}</strong><small>与上一版本比较</small></div>
              </div>
            )}
            {active.regression_detail?.failures.length ? <div className="notice-banner notice-red"><div className="notice-symbol">!</div><div><strong>存在 {active.regression_detail.failures.length} 个退化样例</strong><p>失败样例与预期规则均保存在当前版本中，发布已阻止。</p></div></div> : null}
            <pre className="document-paper">{active.yaml_text}</pre>
          </section>
        )}
      </div>

      {role === 'operator' && (
        <section className="panel">
          <div className="panel-head"><div><span className="eyebrow">创建隔离版本</span><h2>提交 YAML 草稿与回归集</h2></div></div>
          <div className="claim-form">
            <label>城市<input value={city} onChange={(event) => setCity(event.target.value)} /></label>
            <label>生效日期<input type="date" value={effectiveDate} onChange={(event) => setEffectiveDate(event.target.value)} /></label>
          </div>
          <label className="field-label">变更说明<input value={changeNote} onChange={(event) => setChangeNote(event.target.value)} /></label>
          <label className="field-label">法条依据与说明<textarea rows={2} value={legalBasis} onChange={(event) => setLegalBasis(event.target.value)} /></label>
          <label className="field-label">规则 YAML<textarea rows={20} value={yamlText} onChange={(event) => setYamlText(event.target.value)} /></label>
          <label className="field-label">回归集 JSON<textarea rows={8} value={regressionSet} onChange={(event) => setRegressionSet(event.target.value)} /></label>
          <Button disabled={busy || !yamlText.trim() || !changeNote.trim()} onClick={create}>保存规则草稿</Button>
        </section>
      )}
    </div>
  )
}
