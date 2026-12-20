import { useCallback, useEffect, useState } from 'react'
import { api, ApiError, type HandoffTask } from '../api'
import { Badge } from '../components/ui/badge'
import { Button } from '../components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { Textarea } from '../components/ui/textarea'

const labels: Record<string, string> = {
  pending: '待接单',
  withdrawn: '已撤回',
  accepted: '顾问复核中',
  opinion_returned: '意见待查看',
  adopted: '已采纳',
  declined: '暂不采纳',
}

const tones: Record<string, 'secondary' | 'outline' | 'destructive'> = {
  pending: 'secondary',
  accepted: 'outline',
  opinion_returned: 'outline',
  adopted: 'secondary',
  declined: 'outline',
  withdrawn: 'outline',
}

/**
 * B2-style advisor workbench on the current authenticated API.
 * The older frontend branch used a no-login /?advisor=1 route; this view
 * deliberately keeps the current role login, case authorization and CSRF.
 */
export function AdvisorWorkbenchView({ caseId }: { caseId: string | null }) {
  const [tasks, setTasks] = useState<HandoffTask[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [opinion, setOpinion] = useState('')
  const [basis, setBasis] = useState('')
  const [nextAction, setNextAction] = useState('')
  const [formError, setFormError] = useState('')

  const load = useCallback(async () => {
    try {
      const rows = await api.listHandoffs()
      setTasks(rows)
      setError('')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取复核队列')
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load, caseId])

  const scoped = caseId ? tasks.filter((item) => item.case_id === caseId) : []

  const perform = async (action: () => Promise<HandoffTask>, message: string) => {
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const updated = await action()
      setTasks((rows) => rows.map((item) => (item.id === updated.id ? updated : item)))
      setNotice(message)
      if (updated.status === 'opinion_returned') {
        setOpinion('')
        setBasis('')
        setNextAction('')
      }
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '操作失败')
    } finally {
      setBusy(false)
    }
  }

  const submitOpinion = (task: HandoffTask) => {
    const problems: string[] = []
    if (opinion.trim().length < 10) problems.push(`复核意见至少 10 个字（当前 ${opinion.trim().length} 字）`)
    if (basis.trim().length < 2) problems.push('依据与材料来源至少 2 个字')
    if (nextAction.trim().length < 2) problems.push('建议下一步至少 2 个字')
    if (problems.length > 0) {
      setFormError(problems.join('；'))
      return
    }
    setFormError('')
    void perform(
      () =>
        api.submitHandoffOpinion(task.id, {
          opinion: opinion.trim(),
          basis: basis.trim(),
          next_action: nextAction.trim(),
        }),
      '复核意见已提交，等待租客决定是否采纳。',
    )
  }

  return (
    <div className="view-stack">
      <header className="section-header">
        <div>
          <span className="eyebrow">顾问工作台 · 真实登录</span>
          <h1>只处理被授权的任务快照</h1>
          <p>任务由服务端保存快照并独立推进。接单和回填保留当前账号、案件授权和 CSRF 校验。</p>
        </div>
      </header>
      {error && <div className="form-error" role="alert">{error}</div>}
      {notice && <div className="form-success">{notice}</div>}
      {scoped.length === 0 ? (
        <div className="empty-state panel">
          <Badge variant="outline">暂无交接任务</Badge>
          <strong>当前案件没有待处理的交接任务</strong>
          <p>请先在左侧「案件记录」切换到租客授权的案件；任务只显示在当前案件下。</p>
        </div>
      ) : (
        <div className="grid gap-4 xl:grid-cols-2">
          {scoped.map((task) => {
            const canAccept = task.status === 'pending'
            const canAnswer = task.status === 'accepted'
            return (
              <Card key={task.id} className="rounded-2xl border-border/80">
                <CardHeader>
                  <div className="flex flex-wrap items-center gap-2">
                    <CardTitle className="text-[16px] font-semibold">案件 #{task.case_id.slice(0, 8)}</CardTitle>
                    <Badge variant={tones[task.status] ?? 'outline'}>{labels[task.status] ?? task.status}</Badge>
                    {task.escalated_at && <Badge variant="destructive">超时已标记</Badge>}
                  </div>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  <p className="text-[12.5px] leading-5 text-muted-foreground">触发原因：{task.trigger}</p>
                  {canAccept && (
                    <Button
                      className="h-10 rounded-xl px-5"
                      disabled={busy}
                      onClick={() => void perform(() => api.acceptHandoff(task.id), '已接单，可以查看快照并填写意见。')}
                    >
                      接单并查看快照
                    </Button>
                  )}
                  {canAnswer && (
                    <div className="counsel-form space-y-3">
                      <p className="text-[13px] font-medium">填写复核意见</p>
                      <label className="block">
                        复核意见
                        <Textarea
                          rows={4}
                          value={opinion}
                          onChange={(event) => { setOpinion(event.target.value); setFormError('') }}
                          placeholder="合成示例：请补充退租当日房屋状态照片。"
                        />
                      </label>
                      <label className="block">
                        依据与材料来源
                        <Textarea
                          rows={2}
                          value={basis}
                          onChange={(event) => { setBasis(event.target.value); setFormError('') }}
                          placeholder="合成示例：当前存证只覆盖入住时部分区域。"
                        />
                      </label>
                      <label className="block">
                        建议下一步
                        <Textarea
                          rows={2}
                          value={nextAction}
                          onChange={(event) => { setNextAction(event.target.value); setFormError('') }}
                          placeholder="合成示例：补充材料后重新核算并确认。"
                        />
                      </label>
                      {formError && <div className="form-error">{formError}</div>}
                      <Button
                        className="h-10 rounded-xl px-5"
                        disabled={busy}
                        onClick={() => submitOpinion(task)}
                      >
                        提交复核意见
                      </Button>
                    </div>
                  )}
                  {task.opinion && (
                    <div className="rounded-xl border bg-[#fdfbf6] p-3.5">
                      <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">顾问回填</p>
                      <p className="mt-1 whitespace-pre-wrap break-words text-[13.5px] leading-7">{task.opinion.opinion}</p>
                      <p className="mt-2 text-[12px] text-muted-foreground">依据：{task.opinion.basis}</p>
                      <p className="text-[12px] text-muted-foreground">建议：{task.opinion.next_action}</p>
                    </div>
                  )}
                  <details className="text-[12px] text-muted-foreground">
                    <summary className="cursor-pointer">任务快照</summary>
                    <pre className="document-paper mt-2 max-h-72 overflow-auto whitespace-pre-wrap break-words">{JSON.stringify(task.snapshot, null, 2)}</pre>
                  </details>
                </CardContent>
              </Card>
            )
          })}
        </div>
      )}
    </div>
  )
}
