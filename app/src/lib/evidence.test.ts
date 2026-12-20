import { describe, expect, it } from 'vitest'
import type { EvidenceItemView } from '../api'
import {
  answerLabels,
  focusedQuestion,
  itemStatus,
  refStatus,
  stagedKinds,
  uploadableKinds,
} from './evidence'

function item(overrides: Partial<EvidenceItemView> = {}): EvidenceItemView {
  return {
    focus: { itemId: 'item-lock', claimId: null },
    label: '换锁',
    topic: 'deduction',
    status: 'missing',
    required: ['invoice', 'breakdown'],
    missing: ['invoice', 'breakdown'],
    pending: [],
    answers: {},
    refs: [],
    ...overrides,
  }
}

describe('evidence plan view helpers', () => {
  it('keeps a staged kind out of the upload picker until it is archived', () => {
    const view = item({
      refs: [
        {
          evidenceId: 'e-1',
          kind: 'breakdown',
          status: 'staging',
          simulated: false,
        },
      ],
    })
    expect([...stagedKinds(view)]).toEqual(['breakdown'])
    expect(uploadableKinds(view)).toEqual(['invoice'])
  })

  it('offers all missing kinds when nothing is staged', () => {
    expect(uploadableKinds(item())).toEqual(['invoice', 'breakdown'])
  })

  it('does not show answer buttons without a focused item and next kind', () => {
    const plan = {
      focusId: 'item-lock',
      nextKind: 'invoice',
    } as const
    expect(focusedQuestion(plan)).toEqual({ itemId: 'item-lock', kind: 'invoice' })
    expect(focusedQuestion({ ...plan, nextKind: null })).toBeNull()
    expect(focusedQuestion({ ...plan, focusId: null })).toBeNull()
  })

  it('maps server states to user-facing labels without treating staging as archived', () => {
    expect(itemStatus.missing.label).toBe('仍有缺口')
    expect(refStatus.staging.label).toContain('仅暂存')
    expect(refStatus.pending.label).toBe('待核对')
    expect(refStatus.checked.label).toBe('已核对')
    expect(answerLabels.available).toBe('能提供')
  })
})
