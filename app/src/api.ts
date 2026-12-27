import { randomUuid } from './lib/ids'

export type UserRole = 'tenant' | 'counsel' | 'operator' | 'admin'

export interface AuthUser {
  id: string
  phone: string | null
  username: string | null
  display_name: string
  role: UserRole
  role_label: string
  status: 'pending' | 'active' | 'disabled'
}

export interface AuthPayload {
  authenticated: true
  user: AuthUser
  csrf_token: string
}

export interface ServerCase {
  id: string
  title: string
  state: Record<string, unknown>
  revision: number
  access: string
  created_at: string
  updated_at: string
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

let csrfToken = ''

export function setCsrfToken(value: string) {
  csrfToken = value
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (csrfToken && init.method && !['GET', 'HEAD'].includes(init.method.toUpperCase())) {
    headers.set('X-CSRF-Token', csrfToken)
  }
  let response: Response
  try {
    response = await fetch(path, {
      ...init,
      headers,
      credentials: 'include',
    })
  } catch {
    throw new ApiError(0, '无法连接服务端，请确认 FastAPI 已启动')
  }
  const contentType = response.headers.get('content-type') ?? ''
  const payload = contentType.includes('application/json') ? await response.json() : null
  if (!response.ok) {
    const detail = payload?.detail
    const message =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((item) => item.msg).join('；')
          : `请求失败（${response.status}）`
    throw new ApiError(response.status, message)
  }
  return payload as T
}

function reviewHeaders(review: ContractReview) {
  const progress = review.agent && review.agent.status !== 'unavailable' ? review.agent.progressRev : 0
  return { 'X-Review-Version': review.revision + '.' + progress }
}

export const api = {
  me: () =>
    request<AuthPayload | { authenticated: false; user: null; csrf_token: null }>('/api/auth/me'),
  register: (payload: {
    phone: string
    display_name: string
    password: string
    consent_version: string
  }) =>
    request<AuthPayload>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  login: (account: string, password: string) =>
    request<AuthPayload>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ account, password }),
    }),
  logout: () => request<{ logged_out: boolean }>('/api/auth/logout', { method: 'POST' }),
  listCases: () => request<ServerCase[]>('/api/cases'),
  createCase: (title: string, state: unknown) =>
    request<ServerCase>('/api/cases', {
      method: 'POST',
      body: JSON.stringify({ title, state }),
    }),
  updateCase: (caseId: string, payload: { title: string; state: unknown; revision: number }) =>
    request<ServerCase>(`/api/cases/${caseId}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  deleteCase: (caseId: string) =>
    request<{ deleted: boolean; case_id: string }>(`/api/cases/${caseId}`, {
      method: 'DELETE',
    }),
  listStaff: () =>
    request<AuthUser[]>('/api/admin/staff-accounts'),
  createStaff: (payload: {
    username: string
    display_name: string
    role: 'counsel' | 'operator' | 'admin'
    password: string
  }) =>
    request<{ user: AuthUser }>(
      '/api/admin/staff-accounts',
      { method: 'POST', body: JSON.stringify(payload) },
    ),
  patchStaff: (id: string, payload: { role?: string; status?: string }) =>
    request<{ user: AuthUser }>(`/api/admin/staff-accounts/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  uploadFile: (caseId: string, kind: 'contract' | 'evidence' | 'attachment', file: File) => {
    const body = new FormData()
    body.append('kind', kind)
    body.append('file', file)
    return request<ServerFile>(`/api/v1/cases/${caseId}/files`, { method: 'POST', body })
  },
  listContractReviews: (caseId: string) =>
    request<ContractReview[]>(`/api/v1/cases/${caseId}/contract-reviews`),
  startContractReview: (caseId: string, fileId: string, idempotencyKey: string) =>
    request<{ review: ContractReview; job: ProcessingJob; invalidated?: { reconciliations: number; materials: number } }>(
      `/api/v1/cases/${caseId}/contract-reviews`,
      {
        method: 'POST',
        headers: { 'Idempotency-Key': idempotencyKey },
        body: JSON.stringify({ file_id: fileId }),
      },
    ),
  getContractReview: (reviewId: string) =>
    request<ContractReview>(`/api/v1/contract-reviews/${reviewId}`),
  getProcessingJob: (jobId: string) =>
    request<ProcessingJob>(`/api/v1/jobs/${jobId}`),
  correctReviewPage: (review: ContractReview, page: number, text: string, amountsReviewed = false) =>
    request<ContractReview>(`/api/v1/contract-reviews/${review.id}/pages/${page}/correct`, {
      headers: reviewHeaders(review),
      method: 'POST',
      body: JSON.stringify({ text, amounts_reviewed: amountsReviewed }),
    }),
  scanRisks: (reviewId: string, plan: ReviewPlan, passageIds: number[]) =>
    request<ContractReview>(`/api/v1/contract-reviews/${reviewId}/agent/risks`, {
      method: 'POST',
      body: JSON.stringify({
        action: 'review_risks', modelConsent: true, requestId: randomUuid(),
        previewDigest: plan.riskScan.previewDigest, passageIds,
        runId: plan.runId, inputRev: plan.inputRev, expectedProgressRev: plan.progressRev,
      }),
    }),
  semanticReview: (reviewId: string, plan: ReviewPlan, command: SemanticCommand) =>
    request<ContractReview>(`/api/v1/contract-reviews/${reviewId}/agent/semantic`, {
      method: 'POST',
      body: JSON.stringify({
        ...command, requestId: randomUuid(), runId: plan.runId,
        inputRev: plan.inputRev, expectedProgressRev: plan.progressRev,
      }),
    }),
  resolveDeposit: (reviewId: string, plan: ReviewPlan, todoId: string, optionId: string) =>
    request<ContractReview>(`/api/v1/contract-reviews/${reviewId}/agent/actions`, {
      method: 'POST',
      body: JSON.stringify({
        action: 'resolve_deposit', requestId: randomUuid(), runId: plan.runId,
        inputRev: plan.inputRev, expectedProgressRev: plan.progressRev, todoId, optionId,
      }),
    }),
  resolveDepositTotal: (reviewId: string, todoId: string, optionIds: string[]) =>
    request<ContractReview>(`/api/v1/contract-reviews/${reviewId}/deposit-total`, {
      method: 'POST',
      body: JSON.stringify({ todo_id: todoId, option_ids: optionIds }),
    }),
  requestGuidance: (
    reviewId: string,
    plan: ReviewPlan,
    goal: string,
    syntheticConsent: boolean,
    requestId: string = randomUuid(),
  ) =>
    request<ContractReview>(`/api/v1/contract-reviews/${reviewId}/agent/guidance`, {
      method: 'POST',
      body: JSON.stringify({
        action: 'request_guidance', requestId, runId: plan.runId,
        inputRev: plan.inputRev, expectedProgressRev: plan.progressRev, goal, syntheticConsent,
      }),
    }),
  answerGuidance: (
    reviewId: string,
    plan: ReviewPlan,
    questionId: string,
    answer: GuidanceAnswer,
    requestId: string = randomUuid(),
  ) =>
    request<ContractReview>(`/api/v1/contract-reviews/${reviewId}/agent/guidance`, {
      method: 'POST',
      body: JSON.stringify({
        action: 'answer_question', requestId, runId: plan.runId,
        inputRev: plan.inputRev, expectedProgressRev: plan.progressRev,
        questionId, answer, focus: null,
      }),
    }),
  confirmReview: (review: ContractReview) =>
    request<ContractReview>(`/api/v1/contract-reviews/${review.id}/confirm`, { method: 'POST', headers: reviewHeaders(review) }),
  exportRevisionLetter: (reviewId: string) =>
    request<ServerFile>(`/api/v1/contract-reviews/${reviewId}/revision-letter`, {
      method: 'POST',
    }),
  listEvidence: (caseId: string) =>
    request<EvidenceResponse>(`/api/v1/cases/${caseId}/evidence`),
  addEvidence: (
    caseId: string,
    payload: { file_id: string; checklist_key: string; captured_at: string },
  ) =>
    request<{ id: string; status: string; chain_hash: string | null }>(
      `/api/v1/cases/${caseId}/evidence`,
      { method: 'POST', body: JSON.stringify(payload) },
    ),
  archiveEvidence: (evidenceId: string) =>
    request<{ evidence_id: string; job: ProcessingJob }>(
      `/api/v1/evidence/${evidenceId}/archive`,
      { method: 'POST' },
    ),
  getItemPlan: (caseId: string) =>
    request<EvidencePlan>(`/api/v1/cases/${caseId}/agent/items`),
  sendItemCommand: (caseId: string, payload: EvidenceCommand) =>
    request<EvidencePlan>(`/api/v1/cases/${caseId}/agent/items`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteEvidence: (caseId: string, evidenceIds: string[]) =>
    request<{ deleted_ids: string[]; invalidated: boolean }>(`/api/v1/cases/${caseId}/evidence`, {
      method: 'DELETE',
      body: JSON.stringify({ evidence_ids: evidenceIds }),
    }),
  exportEvidence: (caseId: string) =>
    request<{ files: ServerFile[] }>(`/api/v1/cases/${caseId}/evidence/export`, {
      method: 'POST',
    }),
  listClaims: (caseId: string) => request<DepositClaim[]>(`/api/v1/cases/${caseId}/claims`),
  createClaim: (
    caseId: string,
    payload: {
      title: string
      amount: number
      category: string
      description: string
      contract_basis: string | null
      evidence_item_id: string | null
    },
  ) =>
    request<DepositClaim>(`/api/v1/cases/${caseId}/claims`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteClaim: (claimId: string) =>
    request<void>(`/api/v1/claims/${claimId}`, { method: 'DELETE' }),
  updateClaimEvidence: (claim: DepositClaim, evidenceId: string | null) =>
    request<DepositClaim>(`/api/v1/claims/${claim.id}/evidence`, {
      method: 'PUT',
      body: JSON.stringify({ previous_evidence_item_id: claim.evidence_item_id, evidence_item_id: evidenceId }),
    }),
  listReconciliations: (caseId: string) =>
    request<Reconciliation[]>(`/api/v1/cases/${caseId}/reconciliations`),
  createReconciliation: (
    caseId: string,
    payload: {
      deposit_amount: number
      disputed_amount: number
      litigation: boolean
      manual_handoff: boolean
    },
  ) =>
    request<Reconciliation>(`/api/v1/cases/${caseId}/reconciliations`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  confirmReconciliation: (reconciliationId: string) =>
    request<Reconciliation>(`/api/v1/reconciliations/${reconciliationId}/confirm`, {
      method: 'POST',
    }),
  listHandoffs: () => request<HandoffTask[]>('/api/v1/handoffs'),
  createHandoff: (caseId: string, payload: { trigger: string; question?: string; focus?: string; contact?: string; preferred_time?: string }) =>
    request<HandoffTask>(`/api/v1/cases/${caseId}/handoffs`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateHandoff: (handoffId: string, payload: { trigger: string; question?: string; focus?: string; contact?: string; preferred_time?: string }) =>
    request<HandoffTask>(`/api/v1/handoffs/${handoffId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  acceptHandoff: (handoffId: string) =>
    request<HandoffTask>(`/api/v1/handoffs/${handoffId}/accept`, { method: 'POST' }),
  submitHandoffOpinion: (
    handoffId: string,
    payload: { opinion: string; basis: string; next_action: string },
  ) =>
    request<HandoffTask>(`/api/v1/handoffs/${handoffId}/opinion`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  decideHandoff: (handoffId: string, decision: 'adopted' | 'declined') =>
    request<HandoffTask>(`/api/v1/handoffs/${handoffId}/decision`, {
      method: 'POST',
      body: JSON.stringify({ decision }),
    }),
  withdrawHandoff: (handoffId: string) =>
    request<HandoffTask>(`/api/v1/handoffs/${handoffId}/withdraw`, { method: 'POST' }),
  listRuleVersions: () => request<RuleVersion[]>('/api/v1/rule-versions'),
  createRuleVersion: (payload: {
    yaml_text: string
    city: string
    effective_date: string
    change_note: string
    legal_basis: string
    regression_set: Array<{ text: string; expected_rule_ids: string[] }>
  }) =>
    request<RuleVersion>('/api/v1/rule-versions', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  validateRuleVersion: (ruleId: string) =>
    request<RuleVersion>(`/api/v1/rule-versions/${ruleId}/validate`, { method: 'POST' }),
  runRuleRegression: (ruleId: string) =>
    request<RuleVersion>(`/api/v1/rule-versions/${ruleId}/regression`, { method: 'POST' }),
  grayRuleVersion: (ruleId: string) =>
    request<RuleVersion>(`/api/v1/rule-versions/${ruleId}/gray`, { method: 'POST' }),
  releaseRuleVersion: (ruleId: string) =>
    request<RuleVersion>(`/api/v1/rule-versions/${ruleId}/release`, { method: 'POST' }),
  rollbackRuleVersion: (ruleId: string) =>
    request<RuleVersion>(`/api/v1/rule-versions/${ruleId}/rollback`, { method: 'POST' }),
  listMaterials: (caseId: string) =>
    request<DisputeMaterial[]>(`/api/v1/cases/${caseId}/materials`),
  assembleMaterial: (caseId: string, channel: '12315' | 'mediation' | 'small-claims') =>
    request<DisputeMaterial>(`/api/v1/cases/${caseId}/materials`, {
      method: 'POST',
      body: JSON.stringify({ channel }),
    }),
  confirmMaterial: (materialId: string) =>
    request<DisputeMaterial>(`/api/v1/materials/${materialId}/confirm`, { method: 'POST' }),
  updateMaterial: (materialId: string, payload: { fields?: Record<string, string>; events?: Array<{ date: string; type: string; description: string }> }) =>
    request<DisputeMaterial>(`/api/v1/materials/${materialId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  exportMaterial: (materialId: string, includeAppendix = false) =>
    request<ServerFile>(`/api/v1/materials/${materialId}/export`, {
      method: 'POST',
      body: JSON.stringify({ include_appendix: includeAppendix }),
    }),
  listAudit: () =>
    request<
      Array<{
        id: number
        actor_role: string
        action: string
        resource_type: string | null
        resource_id: string | null
        detail: Record<string, unknown>
        created_at: string
      }>
    >('/api/audit'),
  listNotifications: () => request<NotificationItem[]>('/api/v1/notifications'),
  updateNotification: (id: string, payload: { read?: boolean; dismissed?: boolean }) =>
    request<NotificationItem>(`/api/v1/notifications/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  markAllNotificationsRead: () =>
    request<{ marked: number }>('/api/v1/notifications/read-all', { method: 'POST' }),
  listCounselors: () =>
    request<Array<{ id: string; username: string | null; display_name: string }>>(
      '/api/v1/counselors',
    ),
  listCaseAccess: (caseId: string) =>
    request<
      Array<{
        id: string
        user_id: string
        display_name: string
        access_level: string
        created_at: string
      }>
    >(`/api/v1/cases/${caseId}/access`),
  grantCaseAccess: (caseId: string, userId: string) =>
    request<{ id: string; user_id: string; display_name: string; access_level: string }>(
      `/api/v1/cases/${caseId}/access`,
      { method: 'POST', body: JSON.stringify({ user_id: userId }) },
    ),
  exportPersonalData: () =>
    request<{ request_id: string; file: ServerFile }>('/api/v1/me/export', { method: 'POST' }),
  deletionPreview: () => request<DeletionPreview>('/api/v1/me/deletion-preview'),
  deletePersonalData: (password: string) =>
    request<{ request_id: string; status: string; deleted_cases: number }>(
      '/api/v1/me/deletion',
      { method: 'POST', body: JSON.stringify({ password }) },
    ),
}

export interface ServerFile {
  id: string
  case_id: string | null
  kind: string
  original_name: string
  media_type: string
  size_bytes: number
  sha256: string
  status: string
  page_count: number
  created_at: string
  download_url: string
  expires_in: number
  expires_at?: number
}

export interface ProcessingJob {
  id: string
  kind: string
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled'
  stage: string
  progress: number
  result: Record<string, unknown> | null
  error: string | null
  attempts: number
  created_at?: string
  started_at?: string | null
  finished_at?: string | null
}

export interface NotificationItem {
  id: string
  case_id: string | null
  kind: string
  message: string
  link_view?: string | null
  read_at?: string | null
  dismissed_at?: string | null
  created_at: string
}

export interface DeletionPreview {
  cases: number
  files: number
  evidence: number
  reconciliations: number
  materials: number
  handoffs: number
  audit_events: number
  audit_retained: string
  reminder: string
}

export interface ReviewPage {
  page: number
  text: string
  confidence: number
  needs_review: boolean
  corrected?: boolean
  ocr_text?: string
  amounts_reviewed?: boolean
  amount_retry_failed?: boolean
  amount_hints?: Array<{
    field: 'monthly_rent' | 'deposit'
    candidate_fen: number | null
    votes: number
    attempts: number
    variants: Array<{ fen: number; votes: number }>
    box: number[]
  }>
}

export interface RiskFinding {
  rule_id: string
  title: string
  risk_level: 'high' | 'medium' | 'low'
  locator: string
  page: number
  quote: string
  confidence: number | null
  related?: Array<{ page: number; locator: string; quote: string }>
  matched_rules?: string[]
  why: string
  suggestion: string
  evidence: string[]
  basis: string
  rule_version: string | null
  explanation_kind: string
}

type AgentRef = { page: number; text: string }

type Topic = 'wear' | 'repair' | 'deposit'
type Question = { id: 'version' | 'payment' | 'condition' | 'repair' | 'signed' | 'record' | 'photo' | 'bill'; text: string }
export type SemanticAnswer = 'yes' | 'no' | 'unsure'
export type SemanticCommand =
  | { action: 'review_semantics'; syntheticConsent: true }
  | { action: 'answer_semantic'; questionId: Question['id']; answer: SemanticAnswer }

export interface SemanticView {
  status: 'ready' | 'blocked' | 'asking' | 'done' | 'fallback'
  reason: string
  snippets: Array<{ id: number; page: number; topic: Topic; text: string }>
  readings: Array<{ ref: number; label: 'deduct' | 'exempt' | 'tenant' | 'owner' | 'amount' | 'unclear'; text: string; ruleMismatch: string | null }>
  conflicts: Array<{ first: number; second: number; topic: Topic }>
  history: Array<{ question: Question; answer: SemanticAnswer }>
  question: Question | null
  source: 'none' | 'tongji' | 'deepseek' | 'local'
  calls: number
}

export type GuidanceSource = 'provider' | 'rules' | 'fallback' | 'fixture'
export type GuidanceStatus = 'asking' | 'available' | 'unresolved' | 'outdated'
export type GuidanceAnswer = 'available' | 'missing'

export interface ReviewGuidanceQuestion {
  id: string
  text: string
  answer: GuidanceAnswer | null
}

export interface ReviewGuidance {
  source: GuidanceSource
  sourceInputRev: number
  gap: 'payment' | 'version' | 'wear' | 'condition' | 'deduction'
  tool: 'compare_versions' | 'deposit_refs' | 'clause_refs' | 'evidence_gaps' | 'claim_support'
  finding: string
  questions: ReviewGuidanceQuestion[]
  status: GuidanceStatus
  nextTip: string
}

export interface RiskScan {
  status: 'running' | 'ready' | 'blocked' | 'done' | 'fallback'
  reason: string
  retry: boolean
  provider: 'none' | 'tongji' | 'deepseek'
  baseUrl: string
  model: string
  previewDigest: string
  excludedSentences: number
  auxiliary: RiskFinding[]
  passages: Array<{ id: number; page: number; text: string }>
  hints: Array<{ id: number; ref: number; title: string }>
  disputes: Array<{ ruleId: string; title: string; quote: string; page: number; reason: string }>
  skipped: number
  reviewed: number
  accepted: number
  rejected: number
}

export interface ReviewPlan {
  riskScan: RiskScan
  semantic: SemanticView
  guidance?: ReviewGuidance | null
  status: 'ready' | 'waiting_user' | 'failed'
  reason: string
  runId: string
  inputRev: number
  progressRev: number
  depositFen: number | null
  depositRef: string | null
  selectedOptionId: string | null
  selectedRefs: AgentRef[]
  clauseRisk: 'hit' | 'clear' | 'review'
  steps: string[]
  todos: Array<{
    id: string
    kind: 'resolve_deposit' | 'supplement_deposit' | 'check_clause' | 'check_tool'
    message: string
    options: Array<{ id: string; amountFen: number; refs: AgentRef[] }>
  }>
}

export interface ContractReview {
  agent: ReviewPlan | { status: 'unavailable'; reason: string } | null
  id: string
  case_id: string
  file_id: string
  rule_version_id: string | null
  status: string
  revision: number
  pages: ReviewPage[]
  fields: Record<string, { value: unknown; raw: string }>
  findings: RiskFinding[]
  missing_terms: Array<{ key: string; label: string; suggestion: string }>
  revision_letter: string
  error?: string | null
  confirmed_at: string | null
  created_at: string
  updated_at: string
}

export interface EvidenceChecklistItem {
  key: string
  area: string
  label: string
  required: boolean
  hint: string
}

export interface EvidenceItem {
  admission: {
    eligible: boolean
    reason: 'legacy' | 'checked' | 'simulation' | 'staging' | 'invalid' | 'unlinked' | 'pending'
    claim_id: string | null
  }
  id: string
  file_id: string
  file: ServerFile
  checklist_key: string
  captured_at: string
  timestamp_kind: string
  status: 'staging' | 'archived'
  chain_hash: string | null
  archived_at: string | null
}

export interface EvidenceResponse {
  checklist: EvidenceChecklistItem[]
  items: EvidenceItem[]
}

export type EvidenceTopic =
  | 'condition'
  | 'deduction'
  | 'payment'
  | 'authority'
  | 'access'
  | 'relocation'

export type EvidenceKind =
  | 'photo'
  | 'checklist'
  | 'invoice'
  | 'breakdown'
  | 'transfer'
  | 'signed'
  | 'upstream'
  | 'authorization'
  | 'ownership'
  | 'notice'
  | 'messages'
  | 'rider'
  | 'handover'

export type EvidenceAnswer = 'available' | 'missing'
export type EvidenceReferenceStatus = 'staging' | 'pending' | 'checked' | 'invalid'

export interface EvidenceReference {
  evidenceId: string
  kind: EvidenceKind
  status: EvidenceReferenceStatus
  simulated: boolean
}

export interface EvidenceItemView {
  focus: { itemId: string; claimId: string | null }
  label: string
  topic: EvidenceTopic
  status: 'missing' | 'pending' | 'checked'
  required: EvidenceKind[]
  missing: EvidenceKind[]
  pending: EvidenceKind[]
  answers: Partial<Record<EvidenceKind, EvidenceAnswer>>
  refs: EvidenceReference[]
}

export interface EvidencePlan {
  revision: number
  focusId: string | null
  items: EvidenceItemView[]
  statements: string[]
  question: string | null
  nextKind: EvidenceKind | null
  lastEvent: string | null
  names: Record<EvidenceKind, string>
  topics: Record<EvidenceTopic, string>
}

type EvidenceWrite = { expectedRev: number; requestId: string }

export type EvidenceCommand = EvidenceWrite &
  (
    | { action: 'add'; label: string; topic: EvidenceTopic; claimId?: string | null }
    | { action: 'statement'; text: string }
    | { action: 'focus'; itemId: string | null }
    | { action: 'answer'; itemId: string; kind: EvidenceKind; answer: EvidenceAnswer }
    | { action: 'bind'; itemId: string; kind: EvidenceKind; evidenceId: string }
    | { action: 'check' | 'detach'; itemId: string; evidenceId: string }
  )

export interface DepositClaim {
  id: string
  title: string
  amount: number
  category: string
  description: string
  contract_basis: string | null
  evidence_item_id: string | null
  created_at: string
}

export interface ClaimAssessment {
  claim_id: string
  title: string
  amount: number
  support: 'supported' | 'partial' | 'insufficient' | 'excluded'
  contract_basis: string | null
  evidence_item_id: string | null
  deduction_low: number
  deduction_high: number
}

export interface Reconciliation {
  id: string
  case_id: string
  revision: number
  deposit_amount: number
  status: 'draft' | 'confirmed' | 'superseded'
  result: {
    claims: ClaimAssessment[]
    total_claims: number
    refund_low: number
    refund_high: number
    disputed_amount: number
    litigation: boolean
    manual_handoff: boolean
    disclaimer: string
  }
  input_hash: string
  confirmed_at: string | null
  created_at: string
}

export interface HandoffTask {
  id: string
  case_id: string
  trigger: string
  status: 'pending' | 'withdrawn' | 'accepted' | 'opinion_returned' | 'adopted' | 'declined'
  snapshot: Record<string, unknown>
  request?: { question: string; focus: string; contact: string; preferred_time: string } | null
  assigned_to_id: string | null
  opinion: { opinion: string; basis: string; next_action: string; submitted_at: string } | null
  escalated_at: string | null
  created_at: string
  updated_at: string
}

export interface RuleVersion {
  id: string
  version: string
  city: string
  effective_date: string
  status: string
  yaml_text: string
  change_note: string
  legal_basis: string
  regression_set: Array<{ text: string; expected_rule_ids: string[] }>
  metrics: { precision: number; recall: number; f1: number } | null
  regression_detail: { samples: number; failures: unknown[]; passed: boolean; regressed_metrics: string[] } | null
  activated_at: string | null
  rolled_back_at: string | null
}

export interface DisputeMaterial {
  id: string
  case_id: string
  reconciliation_id: string
  channel: '12315' | 'mediation' | 'small-claims'
  status: 'draft' | 'confirmed' | 'invalidated'
  content: {
    version?: number
    title: string
    channel: string
    channel_name?: string
    requirements: string[]
    requirement_status?: Array<{ name: string; status: 'ready' | 'missing' | 'self_prepare'; note: string }>
    evidence_directory: string[]
    evidence_manifest?: Array<{ id: string; sha256: string; name: string; claim_id: string | null; reason: string }>
    timeline: Array<{ at: string; event: string; type?: string; source?: string; date?: string; scope?: 'fact' | 'system' }>
    reconciliation: Record<string, unknown>
    fields?: Record<string, string>
    manual_events?: Array<{ date: string; type: string; description: string }>
    appendix?: string
    inherited?: { from_material_id: string; same_channel: boolean; fields: string[]; events: number }
    word_count?: number
    draft: string
  }
  confirmed_at: string | null
  exported_file_id: string | null
  created_at: string
}
