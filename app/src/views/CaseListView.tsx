import { useId, useMemo, type CSSProperties } from 'react'
import { ArrowRight, Clock3, MapPin } from 'lucide-react'
import type { ServerCase } from '../api'
import { Badge, Button, PageHeader } from '../components/ui'
import { shortDate } from '../lib/files'
import '../case-list.css'

const EMPTY_PHOTO = {
  tenant: { src: '/media/review-signing.jpg', alt: '手写签署文件的装饰示意图' },
  counsel: { src: '/media/advisor-handover.jpg', alt: '交接钥匙的装饰示意图' },
} as const

const FILING_STEPS = ['合同审查', '入住存证', '押金核算', '争议材料'] as const

export function CaseListView({
  cases,
  currentCaseId,
  role,
  busy,
  onCreate,
  onSelect,
}: {
  cases: ServerCase[]
  currentCaseId: string | null
  role: 'tenant' | 'counsel'
  busy: boolean
  onCreate: () => void
  onSelect: (item: ServerCase) => void
}) {
  const idPrefix = useId().replace(/[^a-zA-Z0-9_-]/g, '')
  const isCounsel = role === 'counsel'

  // The API already returns cases by updated_at descending; sort a copy here so the
  // page's "按更新时间" promise still holds if the caller ever passes another order.
  const orderedCases = useMemo(
    () =>
      [...cases].sort((left, right) => {
        const leftTime = new Date(left.updated_at).getTime()
        const rightTime = new Date(right.updated_at).getTime()
        return (Number.isFinite(rightTime) ? rightTime : 0) - (Number.isFinite(leftTime) ? leftTime : 0)
      }),
    [cases],
  )

  const currentCase = currentCaseId ? cases.find((item) => item.id === currentCaseId) ?? null : null
  const description = isCounsel
    ? '查看已授权给你的案件，进入后回填顾问意见。'
    : '按更新时间查看你的租赁案件，进入后可继续合同审查、入住存证、押金核算与争议材料。'

  const emptyPhoto = EMPTY_PHOTO[role]

  return (
    <div className="view-stack case-list-view">
      <PageHeader title="案件列表" description={description}>
        {!isCounsel && (
          <Button
            type="button"
            className="case-list-create"
            disabled={busy}
            aria-busy={busy || undefined}
            onClick={onCreate}
          >
            {busy ? '正在创建…' : '＋ 新建案件'}
          </Button>
        )}
      </PageHeader>

      {orderedCases.length === 0 ? (
        <section className="empty-state panel case-list-empty">
          <img className="empty-photo case-list-empty-photo" src={emptyPhoto.src} alt={emptyPhoto.alt} />
          <Badge tone={isCounsel ? 'medium' : 'neutral'}>{isCounsel ? '尚无获授权案件' : '暂无案件'}</Badge>
          <strong>{isCounsel ? '当前账号还没有获授权的案件' : '还没有租赁案件'}</strong>
          {isCounsel ? (
            <p>租客或管理员将具体案件授权给该账号后，案件会按更新时间显示在这里；进入案件即可回填顾问意见。</p>
          ) : (
            <>
              <p>新建案件后，可以整理合同、入住存证、押金核算和争议材料；所有进度都会保存在同一份案卷里。</p>
              <div className="case-list-empty-actions">
                <Button
                  type="button"
                  disabled={busy}
                  aria-busy={busy || undefined}
                  onClick={onCreate}
                >
                  {busy ? '正在创建…' : '新建案件'}
                </Button>
              </div>
              <div className="case-list-filing">
                <span className="case-list-filing-label">新建案卷后，可依次整理</span>
                <ol className="case-list-filing-list">
                  {FILING_STEPS.map((step, index) => (
                    <li className="case-list-filing-item" key={step}>
                      <span className="case-list-filing-number" aria-hidden="true">
                        {String(index + 1).padStart(2, '0')}
                      </span>
                      {step}
                    </li>
                  ))}
                </ol>
              </div>
            </>
          )}
        </section>
      ) : (
        <>
          <section className="case-list-register" aria-label="案件摘要">
            <div className="case-list-register-lead">
              <span className="case-list-register-seal" aria-hidden="true">
                卷
              </span>
              <div className="case-list-register-copy">
                <span className="case-list-register-label">案件卷宗</span>
                <p className="case-list-register-total">
                  共 <strong className="case-list-register-count">{orderedCases.length}</strong> 个
                  {isCounsel ? '已授权' : ''}案件
                </p>
              </div>
            </div>
            <div className="case-list-register-meta">
              {currentCase && (
                <span className="case-list-register-current">
                  <i className="case-list-register-dot" aria-hidden="true" />
                  <span>当前案件：</span>
                  <strong title={currentCase.title}>{currentCase.title}</strong>
                </span>
              )}
              <span className="case-list-register-order">按更新时间由近到远</span>
            </div>
          </section>

          <ul className="case-list-grid">
            {orderedCases.map((item, index) => {
              const isCurrent = currentCaseId === item.id
              const rawAddress = item.state?.address
              const address = typeof rawAddress === 'string' ? rawAddress.trim() : ''
              const isDemo = Boolean(item.state?.demo) || item.title.includes('示例')
              const titleId = `case-list-title-${idPrefix}-${item.id.replace(/[^a-zA-Z0-9_-]/g, '')}`
              const volume = String(index + 1).padStart(2, '0')
              const cardClassName = [
                'case-list-card',
                isCurrent ? 'case-list-card-is-current' : '',
                isDemo ? 'case-list-card-is-demo' : '',
              ]
                .filter(Boolean)
                .join(' ')

              return (
                <li
                  className="case-list-item"
                  key={item.id}
                  style={{ '--case-list-index': Math.min(index, 8) } as CSSProperties}
                >
                  {/* The whole card is clickable for pointer users; the real <Button> below is the
                      keyboard and screen-reader entry point (one tab stop per case). */}
                  <article
                    className={cardClassName}
                    aria-labelledby={titleId}
                    onClick={() => onSelect(item)}
                  >
                    <div className="case-list-card-top">
                      <span className="case-list-card-index" aria-hidden="true">
                        <span className="case-list-card-index-mark" />
                        <span className="case-list-card-index-label">案卷</span>
                        <span className="case-list-card-index-no">{volume}</span>
                      </span>
                      {(isCurrent || isDemo) && (
                        <span className="case-list-card-badges">
                          {isCurrent && <Badge tone="ok">当前案件</Badge>}
                          {isDemo && <Badge tone="high">示例案件</Badge>}
                        </span>
                      )}
                    </div>

                    <h2 className="case-list-card-title" id={titleId}>
                      {item.title}
                    </h2>

                    {address && (
                      <p className="case-list-card-address">
                        <MapPin size={15} aria-hidden="true" />
                        <span>
                          <span className="visually-hidden">房屋地址：</span>
                          {address}
                        </span>
                      </p>
                    )}

                    <div className="case-list-card-foot">
                      <span className="case-list-card-updated">
                        <Clock3 size={13} aria-hidden="true" />
                        <span>
                          更新于 <time dateTime={item.updated_at}>{shortDate(item.updated_at)}</time>
                        </span>
                      </span>
                      <Button
                        type="button"
                        variant="primary"
                        className="case-list-card-enter"
                        aria-describedby={titleId}
                        aria-current={isCurrent ? 'true' : undefined}
                        onClick={(event) => {
                          event.stopPropagation()
                          onSelect(item)
                        }}
                      >
                        进入案件
                        <ArrowRight size={15} aria-hidden="true" />
                      </Button>
                    </div>
                  </article>
                </li>
              )
            })}
          </ul>
        </>
      )}
    </div>
  )
}
