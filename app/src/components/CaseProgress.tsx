import { useCallback, useEffect, useState } from 'react'
import { api, ApiError } from '../api'
import type { AppView } from '../ui-types'

const steps = [
  { view: 'review' as const, label: '合同审查', hint: '看原句与风险' },
  { view: 'deposit' as const, label: '押金核算', hint: '逐项核对扣款' },
  { view: 'dispute' as const, label: '争议材料', hint: '确认并导出' },
]

type Progress = {
  review: boolean
  deposit: boolean
  dispute: boolean
}

/**
 * Three-step case progress for the tenant workspace.
 * It reads the same FastAPI/PostgreSQL state as the pages; it is not a mock.
 */
export function CaseProgress({
  caseId,
  view,
  onNavigate,
}: {
  caseId: string
  view: AppView
  onNavigate: (view: AppView) => void
}) {
  const [progress, setProgress] = useState<Progress | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    try {
      const [reviews, reconciliations, materials] = await Promise.all([
        api.listContractReviews(caseId),
        api.listReconciliations(caseId),
        api.listMaterials(caseId),
      ])
      setProgress({
        review: Boolean(reviews[0]?.confirmed_at),
        deposit: Boolean(reconciliations.some((row) => row.status === 'confirmed')),
        dispute: Boolean(materials.some((row) => row.status === 'confirmed')),
      })
      setError('')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取案件进度')
    }
  }, [caseId])

  useEffect(() => {
    void load()
  }, [load, view])

  const done = progress
  return (
    <div className="case-progress" aria-label="三步案件进度">
      <div className="case-progress-head">
        <span>案件流程</span>
        <button type="button" onClick={() => void load()}>刷新</button>
      </div>
      {steps.map((step, index) => {
        const complete = Boolean(done && done[step.view])
        const active = view === step.view
        return (
          <button
            type="button"
            key={step.view}
            className={`case-progress-step ${active ? 'on' : ''} ${complete ? 'done' : ''}`}
            aria-current={active ? 'step' : undefined}
            onClick={() => onNavigate(step.view)}
          >
            <span className="case-progress-num">{complete && !active ? '✓' : `0${index + 1}`}</span>
            <span>
              <strong>{step.label}</strong>
              <small>{step.hint}</small>
            </span>
          </button>
        )
      })}
      {error && <small className="case-progress-error">{error}</small>}
    </div>
  )
}
