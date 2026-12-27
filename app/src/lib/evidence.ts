import type {
  EvidenceAnswer,
  EvidenceItemView,
  EvidenceKind,
  EvidencePlan,
  EvidenceReferenceStatus,
  EvidenceTopic,
} from '../api'

export const itemStatus = {
  missing: { label: '仍有缺口', tone: 'medium' },
  pending: { label: '待核对', tone: 'info' },
  checked: { label: '已核对', tone: 'ok' },
} as const

export const refStatus: Record<EvidenceReferenceStatus, { label: string; tone: 'medium' | 'info' | 'ok' | 'high' }> = {
  staging: { label: '待归档（仅暂存）', tone: 'medium' },
  pending: { label: '待核对', tone: 'info' },
  checked: { label: '已核对', tone: 'ok' },
  invalid: { label: '失效或完整性异常', tone: 'high' },
}

export const answerLabels: Record<EvidenceAnswer, string> = {
  available: '能提供',
  missing: '暂时没有',
}

export const topicOrder: EvidenceTopic[] = [
  'condition',
  'deduction',
  'payment',
  'authority',
  'access',
  'relocation',
]

export function stagedKinds(item: EvidenceItemView): Set<EvidenceKind> {
  return new Set(item.refs.filter((ref) => ref.status === 'staging').map((ref) => ref.kind))
}

/** Kinds that still need a file picker. A staged file is linked but not yet archived. */
export function uploadableKinds(item: EvidenceItemView): EvidenceKind[] {
  const staged = stagedKinds(item)
  return item.missing.filter((kind) => !staged.has(kind))
}

export function focusedQuestion(
  plan: Pick<EvidencePlan, 'focusId' | 'nextKind'>,
): { itemId: string; kind: EvidenceKind } | null {
  if (!plan.focusId || !plan.nextKind) return null
  return { itemId: plan.focusId, kind: plan.nextKind }
}
