import { useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react'
import {
  ArrowDown,
  ArrowRight,
  Camera,
  Check,
  CheckCircle2,
  ChevronDown,
  Copy,
  Download,
  FileText,
  FolderArchive,
  Lock,
  Menu,
  RotateCcw,
  Scale,
  ScanLine,
  ShieldCheck,
  X,
} from 'lucide-react'
import type { AuthUser } from '../api'
import { Badge, BrandMark, Button } from '../components/ui'
import { money } from '../lib/files'

export type WorkspaceTarget = 'default' | 'cases' | 'authority'

type RouteTabId = 'review' | 'evidence' | 'deposit' | 'dispute'
type DisputeChannelId = '12315' | 'mediation' | 'small-claims'

const navSections = [
  { id: 'workflow-tour', label: '四条线路' },
  { id: 'case-walkthrough', label: '示例推演' },
  { id: 'lifecycle', label: '适用阶段' },
  { id: 'boundaries', label: '隐私与数据' },
  { id: 'faq', label: '常见疑问' },
] as const

type NavSectionId = (typeof navSections)[number]['id']

const DOSSIER_PREVIEW_DEFAULT = '合同条款、入住照片与退租押金主张在同一案卷中互证'

/**
 * Single source of truth for the homepage sample case.
 * Contract review flags 第五条 as the risky clause; the deposit sheet and the
 * dispute draft both rely on 第六条 and the living-room evidence, so every tab
 * quotes the very same contract text and numbers.
 */
const sampleCase = {
  shortName: '张江一居室',
  period: '2026 退租',
  title: '张江一居室 · 2026 退租',
  depositTotal: 10000,
  clauses: {
    second: '退租验收后七日内返还押金，正常使用产生的自然损耗不得从押金中扣除。',
    fourth: '甲方可自行增设服务项目，费用按甲方届时公布的标准由乙方承担，乙方不得拒绝。',
    fifth: '房屋的一切维修费用均由乙方承担，包括房屋主体结构和固定设施的维修。',
    sixth: '因乙方使用不当造成房屋或设施损坏的，按实际维修费用承担；是否属正常损耗有异议的，以入住验收记录与维修票据为准。',
  },
  claims: {
    wall: {
      name: '墙面修复费',
      amount: 1800,
      clauseLabel: '合同第六条',
      evidence: '客厅 · evidence-living.jpg（区域清单已归档）',
    },
    curtain: {
      name: '窗帘清洗费',
      amount: 300,
      evidence: '暂无对应入住或退租污损存证，暂不计入扣减下限',
    },
  },
} as const

const defaultRefundLow = sampleCase.depositTotal - sampleCase.claims.wall.amount

const routeTabs: Array<{
  id: RouteTabId
  num: string
  label: string
  sub: string
  tone: 'red' | 'green' | 'gold' | 'blue'
}> = [
  { id: 'review', num: '01', label: '合同审查', sub: '风险定位与修改建议', tone: 'red' },
  { id: 'evidence', num: '02', label: '入住存证', sub: '六区归档与原件导出', tone: 'green' },
  { id: 'deposit', num: '03', label: '押金核算', sub: '逐项对照与参考区间', tone: 'gold' },
  { id: 'dispute', num: '04', label: '争议材料', sub: '三种通道与正文/附录', tone: 'blue' },
]

const evidenceZones = [
  { area: '玄关', count: '1 项', file: 'entrance-door.jpg', note: '门锁与入户墙面', required: true },
  { area: '客厅', count: '1 项', file: 'evidence-living.jpg', note: '墙面与踢脚线留档', required: true },
  { area: '卧室', count: '1 项', file: 'bedroom-window.jpg', note: '窗帘、床架与衣柜', required: true },
  { area: '厨房', count: '1 项', file: 'kitchen-appliances.jpg', note: '橱柜台面与燃气灶', required: true },
  { area: '卫生间', count: '1 项', file: 'bath-fixtures.jpg', note: '五金水路与瓷砖', required: true },
  { area: '阳台', count: '1 项', file: 'balcony-drain.jpg', note: '晾衣架与地漏排水', required: false },
] as const

const archiveChecks = [
  { seq: '#01', zone: '玄关', digest: '7c9e41b0…a41b', time: '入住建档记录' },
  { seq: '#02', zone: '客厅', digest: '3f02c89d…d8c1', time: '入住建档记录' },
  { seq: '#03', zone: '卧室', digest: '91ab05e2…6e40', time: '入住建档记录' },
] as const

const channelMeta: Record<
  DisputeChannelId,
  {
    name: string
    docTitle: string
    target: string
    requestSummary: string
    selfPrepare: string[]
  }
> = {
  '12315': {
    name: '12315 投诉',
    docTitle: '住宅租赁押金争议投诉材料',
    target: '市场监管部门消费争议调解入口',
    requestSummary: '请求核查出租方无依据扣款主张，按合同约定与实际损失返还押金。',
    selfPrepare: ['房东扣款通知与聊天记录截图', '本人身份证明复印件'],
  },
  mediation: {
    name: '人民调解',
    docTitle: '住宅租赁押金争议调解申请',
    target: '基层人民调解委员会协商通道',
    requestSummary: '围绕墙面修复实际票据与无依据清洗费展开对照协商，明确双方履行方案。',
    selfPrepare: ['房东沟通记录与转账凭证', '申请人身份证明'],
  },
  'small-claims': {
    name: '小额诉讼',
    docTitle: '民事起诉状草稿（小额诉讼）',
    target: '标的额符合小额诉讼程序的法院立案准备',
    requestSummary: '列明诉请返还金额、合同第六条约定及入住存证时间线，附完整证据目录。',
    selfPrepare: ['出租方主体信息与送达地址', '本人身份证件及付款流水'],
  },
}

const sampleSuggestionText =
  '房屋主体结构及正常使用产生的自然损耗由出租方承担维修；因承租人使用不当造成的损坏，按实际维修费用承担。'

const faqItems = [
  {
    q: '不开启大模型审查，可以使用租安完成全部流程吗？',
    a: '可以。合同文本提取、风险提示、入住照片归档、押金核算和争议材料都在本地完成；不开启模型审查，也能导出修订函、存证包和争议材料。',
  },
  {
    q: '如果使用大模型风险审查，我的合同隐私如何控制？',
    a: '系统先在本地对姓名、地址、金额和日期作脱敏或编号替换；发送前会展示可逐段勾选的预览列表，你可以排除仍含敏感信息的片段。合同原文件、账号和案件号不会随条文发送，并且只有你单独勾选同意后才会发出。',
  },
  {
    q: '入住存证里的 SHA-256 哈希链和记录时间代表什么？',
    a: '照片归档时会计算文件 SHA-256 摘要并串联前序哈希，同时保存归档记录时间，便于自查文件未被改动及留存时间脉络；导出存证包时包含 originals/ 原件文件夹、存证清单 PDF、manifest.json 与校验清单。',
  },
  {
    q: '系统会替我向 12315、调解机构或法院提交材料吗？',
    a: '材料由你核对后自行导出和提交；是否投诉、调解或起诉，由你决定。争议材料会分开导出“正文版 PDF”与“含核对数据附录的完整版 PDF”，方便按通道要求选用。',
  },
  {
    q: '页面中的「张江一居室 · 2026 退租」是真实案件吗？',
    a: '是示例案件。登录工作台后，你可以新建自己的案件，也可以先建一个演示案件熟悉流程。',
  },
] as const

export function HomeView({
  authenticatedUser,
  onNavigateAuth,
  onEnterWorkspace,
}: {
  authenticatedUser: AuthUser | null
  onNavigateAuth: (tab: 'login' | 'register') => void
  onEnterWorkspace: (target?: WorkspaceTarget) => void
}) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [activeRoute, setActiveRoute] = useState<RouteTabId>('review')
  const [tourChannel, setTourChannel] = useState<DisputeChannelId>('12315')
  const [clauseHighlighted, setClauseHighlighted] = useState(true)
  const [copiedSuggestion, setCopiedSuggestion] = useState(false)

  // Interactive example state: 张江一居室 · 2026 退租
  const [wallClaimSupported, setWallClaimSupported] = useState(true)
  const [curtainClaimSupported, setCurtainClaimSupported] = useState(false)
  const [walkthroughChannel, setWalkthroughChannel] = useState<DisputeChannelId>('12315')
  const [openFaq, setOpenFaq] = useState<number | null>(0)

  // Top navigation: the active link follows scroll position. The pill itself is
  // driven imperatively from scroll progress (see the effect below) so it can
  // glide continuously instead of hopping between links on fast scrolls.
  const [activeNav, setActiveNav] = useState<NavSectionId | null>(null)
  // Hero dossier interactions: hovering an index row previews its takeaway,
  // hovering a claim highlights the matching slice of the deposit meter.
  const [hoveredRoute, setHoveredRoute] = useState<RouteTabId | null>(null)
  const [hoveredClaim, setHoveredClaim] = useState<'wall' | 'curtain' | null>(null)
  const navListRef = useRef<HTMLElement>(null)
  const navIndicatorRef = useRef<HTMLSpanElement>(null)
  const dossierWrapRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    document.title = '租安 LeaseGuard · 面向个人住宅租客的证据与押金核算工作台'
  }, [])

  // Scroll-linked navigation indicator.
  // While scrolling, the pill is driven directly from scroll progress: it
  // interpolates between index links inside a hand-over band before each
  // section boundary, so fast flicks glide instead of hopping. When scrolling
  // stops it eases onto the nearest link. The active link (colour + aria) flips
  // at the hand-over midpoint so it always agrees with the nearest link.
  useEffect(() => {
    const container = navListRef.current
    const indicator = navIndicatorRef.current
    if (!container || !indicator) return
    let disposed = false
    let scrollFrame = 0
    let idleTimer: number | null = null
    let itemRects: Array<{ left: number; width: number }> = []
    let pillLeft = 0
    let pillWidth = 0
    let pillOpacity = 0
    let lastActive: NavSectionId | null | undefined
    const FADE = 120
    const SNAP_TRANSITION =
      'transform 200ms cubic-bezier(0.22, 0.8, 0.28, 1), width 200ms cubic-bezier(0.22, 0.8, 0.28, 1), opacity 160ms ease'

    const measureItems = () => {
      itemRects = navSections.map((section) => {
        const button = container.querySelector<HTMLButtonElement>(`button[data-nav="${section.id}"]`)
        return button ? { left: button.offsetLeft, width: button.offsetWidth } : { left: 0, width: 0 }
      })
    }

    const paintPill = (left: number, width: number, opacity: number, transition: string) => {
      pillLeft = left
      pillWidth = width
      pillOpacity = opacity
      if (indicator.style.transition !== transition) indicator.style.transition = transition
      indicator.style.transform = `translate3d(${left.toFixed(2)}px, -50%, 0)`
      indicator.style.width = `${Math.max(0, width).toFixed(2)}px`
      indicator.style.opacity = opacity.toFixed(3)
    }

    const computeState = () => {
      const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
      const probe = window.innerWidth <= 960 ? 120 : 156
      const scrollY = window.scrollY
      const anchors = navSections.map((section) => {
        const element = document.getElementById(section.id)
        return element ? element.getBoundingClientRect().top + scrollY - probe : Number.POSITIVE_INFINITY
      })
      const last = navSections.length - 1
      if (!itemRects.length || anchors.some((value) => !Number.isFinite(value))) {
        return { activeIndex: null as number | null, left: 0, width: 0, opacity: 0, reducedMotion }
      }
      if (scrollY < anchors[0] - FADE) {
        return { activeIndex: null as number | null, left: itemRects[0].left, width: itemRects[0].width, opacity: 0, reducedMotion }
      }
      if (scrollY < anchors[0]) {
        const ramp = (scrollY - (anchors[0] - FADE)) / FADE
        return {
          activeIndex: null as number | null,
          left: itemRects[0].left,
          width: itemRects[0].width,
          opacity: reducedMotion ? 0 : Math.min(1, Math.max(0, ramp)),
          reducedMotion,
        }
      }
      if (scrollY >= anchors[last]) {
        return {
          activeIndex: last as number | null,
          left: itemRects[last].left,
          width: itemRects[last].width,
          opacity: 1,
          reducedMotion,
        }
      }
      let index = 0
      for (let i = 0; i < last; i += 1) {
        if (scrollY >= anchors[i] && scrollY < anchors[i + 1]) {
          index = i
          break
        }
      }
      const span = anchors[index + 1] - anchors[index]
      // Hand-over band: the pill holds on the current link for most of the
      // section, then glides to the next link over the last ≤300px before the
      // boundary. This makes fast scrolls continuous without slow drift.
      const band = Math.min(300, Math.max(140, span * 0.5))
      const boundaryStart = anchors[index + 1] - band
      const progress = scrollY <= boundaryStart ? 0 : Math.min(1, Math.max(0, (scrollY - boundaryStart) / band))
      // Reduced motion: switch discretely at the midpoint instead of gliding.
      const eased = reducedMotion ? (progress < 0.5 ? 0 : 1) : progress * progress * (3 - 2 * progress)
      const from = itemRects[index]
      const to = itemRects[index + 1]
      return {
        activeIndex: (eased < 0.5 ? index : index + 1) as number | null,
        left: from.left + (to.left - from.left) * eased,
        width: from.width + (to.width - from.width) * eased,
        opacity: 1,
        reducedMotion,
      }
    }

    const syncActive = (index: number | null) => {
      const next = index === null ? null : navSections[index].id
      if (next === lastActive) return
      lastActive = next
      setActiveNav(next)
    }

    const update = (mode: 'scroll' | 'idle' | 'instant') => {
      if (disposed) return
      const state = computeState()
      syncActive(state.activeIndex)
      if (state.activeIndex === null) {
        // Fade out in place while scrolling; settle fully hidden when idle.
        if (mode === 'scroll' && !state.reducedMotion) {
          paintPill(state.left, state.width, state.opacity, 'none')
        } else {
          const fadeOut = mode === 'idle' && !state.reducedMotion && pillOpacity > 0.01
          paintPill(pillLeft, pillWidth, 0, fadeOut ? SNAP_TRANSITION : 'none')
        }
        return
      }
      const target = itemRects[state.activeIndex]
      if (mode === 'scroll') {
        paintPill(state.left, state.width, state.opacity, 'none')
      } else {
        paintPill(
          target.left,
          target.width,
          state.reducedMotion ? 1 : state.opacity,
          mode === 'idle' && !state.reducedMotion ? SNAP_TRANSITION : 'none',
        )
      }
    }

    const onScroll = () => {
      if (idleTimer !== null) {
        window.clearTimeout(idleTimer)
        idleTimer = null
      }
      if (!scrollFrame) {
        scrollFrame = window.requestAnimationFrame(() => {
          scrollFrame = 0
          update('scroll')
        })
      }
      idleTimer = window.setTimeout(() => {
        idleTimer = null
        update('idle')
      }, 140)
    }

    const onLayoutChange = () => {
      if (disposed) return
      measureItems()
      update(idleTimer !== null ? 'scroll' : 'idle')
    }

    measureItems()
    update('instant')
    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('resize', onLayoutChange)
    const navObserver = new ResizeObserver(onLayoutChange)
    navObserver.observe(container)
    const main = document.getElementById('top') ?? document.querySelector('main')
    const mainObserver = main ? new ResizeObserver(onLayoutChange) : null
    if (main && mainObserver) mainObserver.observe(main)
    if (document.fonts?.ready) void document.fonts.ready.then(onLayoutChange)

    return () => {
      disposed = true
      if (scrollFrame) window.cancelAnimationFrame(scrollFrame)
      if (idleTimer !== null) window.clearTimeout(idleTimer)
      navObserver.disconnect()
      mainObserver?.disconnect()
      window.removeEventListener('scroll', onScroll)
      window.removeEventListener('resize', onLayoutChange)
    }
  }, [])

  const depositTotal = sampleCase.depositTotal
  const dossierRoutePreviews = useMemo<Record<RouteTabId, string>>(
    () => ({
      review: '高风险 · 第五条：主体结构与自然损耗维修责任全部转嫁',
      evidence: '玄关、客厅、卧室、厨房、卫生间、阳台六区已归档',
      deposit: `合同押金 ${money(depositTotal)} − 计入参考扣减 ${money(sampleCase.claims.wall.amount)} = 参考下限 ${money(defaultRefundLow)}`,
      dispute: '12315 / 人民调解 / 小额诉讼三通道，正文与自查附页分开导出',
    }),
    [depositTotal],
  )
  const walkthroughStats = useMemo(() => {
    const wallDeduction = wallClaimSupported ? sampleCase.claims.wall.amount : 0
    const curtainDeduction = curtainClaimSupported ? sampleCase.claims.curtain.amount : 0
    const includedDeduction = wallDeduction + curtainDeduction
    const totalClaims = sampleCase.claims.wall.amount + sampleCase.claims.curtain.amount
    const excludedAmount = totalClaims - includedDeduction
    const refundLow = Math.max(0, depositTotal - includedDeduction)
    const refundHigh = depositTotal
    const isDefault = wallClaimSupported && !curtainClaimSupported
    const excludedReasons: string[] = []
    if (!wallClaimSupported) excludedReasons.push('墙面修复费属自然损耗')
    if (!curtainClaimSupported) excludedReasons.push('窗帘清洗费缺乏合同依据与退租存证')
    return {
      includedDeduction,
      excludedAmount,
      excludedReasons,
      refundLow,
      refundHigh,
      isDefault,
    }
  }, [wallClaimSupported, curtainClaimSupported, depositTotal])

  const copySuggestion = async () => {
    try {
      await navigator.clipboard.writeText(sampleSuggestionText)
      setCopiedSuggestion(true)
      window.setTimeout(() => setCopiedSuggestion(false), 2400)
    } catch {
      setCopiedSuggestion(true)
      window.setTimeout(() => setCopiedSuggestion(false), 2400)
    }
  }

  const jumpTo = (id: string) => {
    setMobileMenuOpen(false)
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    // Wait for the mobile drawer to collapse before measuring the target;
    // otherwise the layout shift makes the smooth scroll overshoot.
    window.setTimeout(() => {
      const element = document.getElementById(id)
      if (element) element.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' })
    }, 80)
  }

  const resetDossierTilt = () => {
    const node = dossierWrapRef.current
    if (!node) return
    node.style.setProperty('--tilt-x', '0')
    node.style.setProperty('--tilt-y', '0')
    node.style.setProperty('--glow-x', '52%')
    node.style.setProperty('--glow-y', '34%')
  }

  const handleDossierPointerMove = (event: ReactPointerEvent<HTMLDivElement>) => {
    if (event.pointerType !== 'mouse') return
    const node = dossierWrapRef.current
    if (!node) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const rect = node.getBoundingClientRect()
    const px = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width))
    const py = Math.min(1, Math.max(0, (event.clientY - rect.top) / rect.height))
    node.style.setProperty('--tilt-x', (px - 0.5).toFixed(3))
    node.style.setProperty('--tilt-y', (py - 0.5).toFixed(3))
    node.style.setProperty('--glow-x', `${(px * 100).toFixed(1)}%`)
    node.style.setProperty('--glow-y', `${(py * 100).toFixed(1)}%`)
  }

  const dossierRouteHover = (id: RouteTabId) => ({
    onMouseEnter: () => setHoveredRoute(id),
    onMouseLeave: () => setHoveredRoute((current) => (current === id ? null : current)),
    onFocus: () => setHoveredRoute(id),
    onBlur: () => setHoveredRoute((current) => (current === id ? null : current)),
  })

  const canOpenAuthority = authenticatedUser?.role === 'tenant' || authenticatedUser?.role === 'admin'
  const canOpenCaseList = authenticatedUser?.role === 'tenant' || authenticatedUser?.role === 'counsel'
  const showSecondaryCta = !authenticatedUser || canOpenCaseList || canOpenAuthority

  const openWorkspace = (target: WorkspaceTarget = 'default') => onEnterWorkspace(target)

  const primaryAction = () => {
    if (authenticatedUser) openWorkspace('default')
    else onNavigateAuth('register')
  }

  const secondaryAction = () => {
    if (!authenticatedUser) {
      onNavigateAuth('login')
      return
    }
    if (canOpenCaseList) openWorkspace('cases')
    else if (canOpenAuthority) openWorkspace('authority')
    else openWorkspace('default')
  }

  const secondaryLabel = authenticatedUser
    ? canOpenCaseList
      ? '查看案件列表'
      : canOpenAuthority
        ? '进入授权与数据'
        : '进入工作台'
    : '登录工作台'

  const authorityAction = () => {
    if (!authenticatedUser) {
      onNavigateAuth('register')
      return
    }
    openWorkspace(canOpenAuthority ? 'authority' : 'default')
  }

  return (
    <div className="home-page">
      <header className="home-nav-wrap">
        <div className="home-container home-nav">
          <a
            href="#top"
            className="home-brand"
            onClick={(event) => {
              event.preventDefault()
              window.scrollTo({ top: 0, behavior: 'smooth' })
              setMobileMenuOpen(false)
            }}
          >
            <BrandMark size={36} />
            <span className="home-brand-text">
              <strong>租安</strong>
              <small>LeaseGuard</small>
            </span>
          </a>

          <nav className="home-nav-links" aria-label="页面导航" ref={navListRef}>
            <span className="home-nav-indicator" aria-hidden="true" ref={navIndicatorRef} />
            {navSections.map((section) => (
              <button
                key={section.id}
                type="button"
                data-nav={section.id}
                className={activeNav === section.id ? 'is-active' : ''}
                aria-current={activeNav === section.id ? 'location' : undefined}
                onClick={() => jumpTo(section.id)}
              >
                {section.label}
              </button>
            ))}
          </nav>

          <div className="home-nav-actions">
            {authenticatedUser ? (
              <Button onClick={() => openWorkspace('default')}>
                进入工作台（{authenticatedUser.display_name}）
                <ArrowRight size={15} />
              </Button>
            ) : (
              <>
                <Button variant="secondary" onClick={() => onNavigateAuth('login')}>登录</Button>
                <Button onClick={() => onNavigateAuth('register')}>
                  注册建档
                  <ArrowRight size={15} />
                </Button>
              </>
            )}
            <button
              type="button"
              className="home-mobile-toggle"
              aria-label={mobileMenuOpen ? '关闭导航菜单' : '打开导航菜单'}
              aria-expanded={mobileMenuOpen}
              onClick={() => setMobileMenuOpen((open) => !open)}
            >
              {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <div className="home-mobile-drawer">
            <div className="home-container home-mobile-drawer-inner">
              {navSections.map((section) => (
                <button
                  key={section.id}
                  type="button"
                  className={activeNav === section.id ? 'is-active' : ''}
                  aria-current={activeNav === section.id ? 'location' : undefined}
                  onClick={() => jumpTo(section.id)}
                >
                  {section.label}
                </button>
              ))}
              <div className="home-mobile-drawer-cta">
                {authenticatedUser ? (
                  <>
                    <Button className="full-width" onClick={() => openWorkspace('default')}>进入工作台</Button>
                    {canOpenCaseList && (
                      <Button variant="secondary" className="full-width" onClick={() => openWorkspace('cases')}>查看案件列表</Button>
                    )}
                    {!canOpenCaseList && canOpenAuthority && (
                      <Button variant="secondary" className="full-width" onClick={() => openWorkspace('authority')}>进入授权与数据</Button>
                    )}
                  </>
                ) : (
                  <>
                    <Button variant="secondary" onClick={() => onNavigateAuth('login')}>登录</Button>
                    <Button onClick={() => onNavigateAuth('register')}>注册建档</Button>
                  </>
                )}
              </div>
            </div>
          </div>
        )}
      </header>

      <main id="top">
        {/* 1. Hero Spread */}
        <section className="home-hero">
          <div className="home-container home-hero-grid">
            <div className="home-hero-copy">
              <span className="home-eyebrow">
                <span className="home-eyebrow-seal" aria-hidden="true" />
                面向个人住宅租客 · 证据与押金核算工作台
              </span>
              <h1>
                <span>签约先看清条款，</span>
                <span>退租算清每一笔<span className="home-hero-mark">押金</span>。</span>
              </h1>
              <p className="home-hero-lead">
                租安 LeaseGuard 把合同、入住照片、押金扣款与争议材料收进同一份案件卷宗。
                每条风险都能回到原文，每项扣款对照合同依据与存证，由你本人核对并导出。
              </p>

              <div className="home-hero-cta">
                <Button className="home-cta-primary" onClick={primaryAction}>
                  {authenticatedUser ? '进入我的工作台' : '新建我的租赁案件'}
                  <ArrowRight size={16} />
                </Button>
                {showSecondaryCta && (
                  <Button variant="secondary" className="home-cta-secondary" onClick={secondaryAction}>
                    {secondaryLabel}
                  </Button>
                )}
                <button type="button" className="home-hero-anchor" onClick={() => jumpTo('case-walkthrough')}>
                  体验「张江一居室」示例推演
                  <ArrowDown size={15} />
                </button>
              </div>

              <dl className="home-hero-facts">
                <div>
                  <dt>合同风险</dt>
                  <dd>定位到原文条款，附修改建议与修订函</dd>
                </div>
                <div>
                  <dt>入住照片</dt>
                  <dd>按六个区域归档，退租时对照当时的房况</dd>
                </div>
                <div>
                  <dt>押金能退多少</dt>
                  <dd>逐项核对依据与存证，给出参考返还区间</dd>
                </div>
              </dl>
            </div>

            {/* Archival Case Folder + Sample Dossier Sheet */}
            <div
              className="home-hero-dossier-wrap"
              ref={dossierWrapRef}
              data-claim={hoveredClaim ?? undefined}
              onPointerMove={handleDossierPointerMove}
              onPointerLeave={resetDossierTilt}
              onPointerCancel={resetDossierTilt}
            >
              <div className="home-dossier-back" aria-hidden="true">
                <div className="home-dossier-rings" />
                <div className="home-dossier-spine">
                  <span>CASE ARCHIVE · 2026</span>
                  <span>LEASEGUARD</span>
                </div>
              </div>

              <article className="home-dossier-sheet" aria-label={`${sampleCase.title}示例案件卷宗预览`}>
                <header className="home-dossier-head">
                  <div className="home-dossier-tags">
                    <span className="home-sample-tag">示例案件</span>
                    <span>案件卷宗 · 01–04</span>
                    <span className="home-dossier-hint">悬停预览 · 点击进入</span>
                  </div>
                  <span className="home-dossier-deposit">合同押金 {money(depositTotal)}</span>
                </header>

                <div className="home-dossier-title-block">
                  <h2>{sampleCase.title}</h2>
                  <p
                    key={hoveredRoute ?? 'default'}
                    className="home-dossier-preview"
                    aria-live="polite"
                  >
                    {hoveredRoute ? dossierRoutePreviews[hoveredRoute] : DOSSIER_PREVIEW_DEFAULT}
                  </p>
                </div>

                <div className="home-dossier-routes">
                  <button
                    type="button"
                    className="home-dossier-route route-red"
                    {...dossierRouteHover('review')}
                    onClick={() => {
                      setHoveredRoute(null)
                      setActiveRoute('review')
                      jumpTo('workflow-tour')
                    }}
                  >
                    <i>01</i>
                    <strong>合同审查</strong>
                    <span>定位至第五条维修责任风险</span>
                  </button>
                  <button
                    type="button"
                    className="home-dossier-route route-green"
                    {...dossierRouteHover('evidence')}
                    onClick={() => {
                      setHoveredRoute(null)
                      setActiveRoute('evidence')
                      jumpTo('workflow-tour')
                    }}
                  >
                    <i>02</i>
                    <strong>入住存证</strong>
                    <span>客厅等 6 区归档 · 原件可导出</span>
                  </button>
                  <button
                    type="button"
                    className="home-dossier-route route-gold"
                    {...dossierRouteHover('deposit')}
                    onClick={() => {
                      setHoveredRoute(null)
                      setActiveRoute('deposit')
                      jumpTo('workflow-tour')
                    }}
                  >
                    <i>03</i>
                    <strong>押金核算</strong>
                    <span>参考返还 {money(defaultRefundLow)} – {money(depositTotal)}</span>
                  </button>
                  <button
                    type="button"
                    className="home-dossier-route route-blue"
                    {...dossierRouteHover('dispute')}
                    onClick={() => {
                      setHoveredRoute(null)
                      setActiveRoute('dispute')
                      jumpTo('workflow-tour')
                    }}
                  >
                    <i>04</i>
                    <strong>争议材料</strong>
                    <span>12315 / 人民调解 / 小额诉讼</span>
                  </button>
                </div>

                <div className="home-dossier-ledger">
                  <button
                    type="button"
                    className="home-dossier-claim is-included"
                    title="去示例推演中切换这项主张"
                    onMouseEnter={() => setHoveredClaim('wall')}
                    onMouseLeave={() => setHoveredClaim((current) => (current === 'wall' ? null : current))}
                    onFocus={() => setHoveredClaim('wall')}
                    onBlur={() => setHoveredClaim((current) => (current === 'wall' ? null : current))}
                    onClick={() => {
                      setHoveredClaim(null)
                      jumpTo('case-walkthrough')
                    }}
                  >
                    <span>{sampleCase.claims.wall.name} · {money(sampleCase.claims.wall.amount)}</span>
                    <small>有{sampleCase.claims.wall.clauseLabel}依据 + 客厅存证</small>
                  </button>
                  <button
                    type="button"
                    className="home-dossier-claim is-excluded"
                    title="去示例推演中切换这项主张"
                    onMouseEnter={() => setHoveredClaim('curtain')}
                    onMouseLeave={() => setHoveredClaim((current) => (current === 'curtain' ? null : current))}
                    onFocus={() => setHoveredClaim('curtain')}
                    onBlur={() => setHoveredClaim((current) => (current === 'curtain' ? null : current))}
                    onClick={() => {
                      setHoveredClaim(null)
                      jumpTo('case-walkthrough')
                    }}
                  >
                    <span>{sampleCase.claims.curtain.name} · {money(sampleCase.claims.curtain.amount)}</span>
                    <small>无依据 · 未计入扣减</small>
                  </button>
                </div>

                <div
                  className="home-dossier-meter"
                  role="img"
                  aria-label={`押金去向：合同押金 ${money(depositTotal)}，计入参考扣减 ${money(sampleCase.claims.wall.amount)}，参考返还 ${money(defaultRefundLow)} 至 ${money(depositTotal)}；窗帘清洗费 ${money(sampleCase.claims.curtain.amount)} 未计入扣减。`}
                >
                  <div className="home-dossier-meter-head">
                    <span>押金去向</span>
                    <span className="home-dossier-meter-legend">
                      <em className="is-deduct">计入扣减 {money(sampleCase.claims.wall.amount)}</em>
                      <em className="is-excluded">未计入 {money(sampleCase.claims.curtain.amount)}</em>
                    </span>
                  </div>
                  <div className="home-dossier-meter-track" aria-hidden="true">
                    <i
                      className="home-dossier-meter-deduct"
                      style={{ width: `${(sampleCase.claims.wall.amount / depositTotal) * 100}%` }}
                    />
                    <i
                      className="home-dossier-meter-refund"
                      style={{ width: `${(defaultRefundLow / depositTotal) * 100}%` }}
                    />
                    <i
                      className="home-dossier-meter-excluded"
                      style={{ width: `${(sampleCase.claims.curtain.amount / depositTotal) * 100}%` }}
                    />
                  </div>
                </div>

                <footer className="home-dossier-foot">
                  <span className="home-dossier-seal" aria-hidden="true">
                    租安
                    <br />
                    案卷
                  </span>
                  <div className="home-dossier-range">
                    <small>参考返还区间</small>
                    <strong>{money(defaultRefundLow)} – {money(depositTotal)}</strong>
                  </div>
                </footer>
              </article>
            </div>
          </div>
        </section>

        {/* 2. Contrast Ledger Strip */}
        <section className="home-section home-contrast-section">
          <div className="home-container">
            <div className="home-contrast-card">
              <div className="home-contrast-col is-before">
                <span className="home-col-kicker">退租时常见的被动处境</span>
                <h2>散落在相册和聊天框里的事实，很难在<span className="home-nowrap">争议时说清</span></h2>
                <ul>
                  <li>
                    <strong>条款记不清原文</strong>
                    <span>只记得签过合同，翻不到自然损耗与维修边界写在哪一条。</span>
                  </li>
                  <li>
                    <strong>入住照片没留结构</strong>
                    <span>相册里混着生活照，退租被指出污渍时对不上当时房况。</span>
                  </li>
                  <li>
                    <strong>扣款名目混在一起</strong>
                    <span>有依据的维修费和随口提出的清洗费捆在一起，很难逐项核减。</span>
                  </li>
                  <li>
                    <strong>维权文书无从下笔</strong>
                    <span>想走 12315、人民调解或小额诉讼，不知道证据目录怎么列。</span>
                  </li>
                </ul>
              </div>

              <div className="home-contrast-col is-after">
                <span className="home-col-kicker">租安工作台的整理秩序</span>
                <h2>把四步工作流收进同一案卷，每项判断<span className="home-nowrap">都有来源可查</span></h2>
                <ul>
                  <li>
                    <strong>风险卡直连原文段落</strong>
                    <span>每处风险拆清原因、建议表述与应留证据，一键回到原文。</span>
                  </li>
                  <li>
                    <strong>按六大区域归档入住照</strong>
                    <span>玄关、客厅、卧室、厨房、卫生间、阳台六区归档，原件可导出。</span>
                  </li>
                  <li>
                    <strong>依据不足的主张单独标出</strong>
                    <span>逐项核对合同依据与存证，未计入扣减单独列示。</span>
                  </li>
                  <li>
                    <strong>正文与自查附录分开导出</strong>
                    <span>按所选通道生成草稿、时间线与附件清单，正文和自查附录分开。</span>
                  </li>
                </ul>
              </div>
            </div>
          </div>
        </section>

        {/* 3. Interactive Four-Route Workbench Tour */}
        <section id="workflow-tour" className="home-section">
          <div className="home-container">
            <header className="home-section-head">
              <span className="home-eyebrow">
                <span className="home-eyebrow-seal" aria-hidden="true" />
                工作台四条核心线路
              </span>
              <h2>每一步确认、版本更替与证据来源，都在<span className="home-nowrap">同一案件里串联</span></h2>
              <p>
                点击切换，看看四条线路各自长什么样。合同或存证一变，旧的核算与材料会自动标记失效，不会拿着过时数字去提交材料。
              </p>
            </header>

            <div className="home-tour-tabs" role="tablist" aria-label="四条业务线路">
              {routeTabs.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  role="tab"
                  aria-selected={activeRoute === item.id}
                  aria-controls={`tour-panel-${item.id}`}
                  className={`home-tour-tab tone-${item.tone} ${activeRoute === item.id ? 'is-active' : ''}`}
                  onClick={() => setActiveRoute(item.id)}
                >
                  <span className="home-tour-tab-num">{item.num}</span>
                  <span className="home-tour-tab-copy">
                    <strong>{item.label}</strong>
                    <small>{item.sub}</small>
                  </span>
                </button>
              ))}
            </div>

            <div className="home-tour-stage" role="tabpanel" id={`tour-panel-${activeRoute}`}>
              {activeRoute === 'review' && (
                <div className="home-stage-grid home-stage-review">
                  <div className="home-stage-pane home-clause-pane">
                    <div className="home-pane-bar">
                      <span className="home-pane-label">
                        <FileText size={15} />
                        合同原文 · 张江一居室
                      </span>
                      <button
                        type="button"
                        className={`home-inline-action ${clauseHighlighted ? 'is-active' : ''}`}
                        onClick={() => setClauseHighlighted((value) => !value)}
                      >
                        <ScanLine size={14} />
                        {clauseHighlighted ? '已定位至第五条' : '定位原文'}
                      </button>
                    </div>
                    <div className="home-clause-sheet">
                      <p className="home-clause-muted">
                        <strong>第二条</strong> {sampleCase.clauses.second}
                      </p>
                      <p className="home-clause-muted">
                        <strong>第四条</strong> {sampleCase.clauses.fourth}
                      </p>
                      <p className={`home-clause-focus ${clauseHighlighted ? 'is-lit' : ''}`}>
                        <strong>第五条</strong> {sampleCase.clauses.fifth}
                      </p>
                      <p className="home-clause-ref">
                        <strong>第六条</strong> {sampleCase.clauses.sixth}
                        <span className="home-clause-ref-tag">押金核算引用</span>
                      </p>
                    </div>
                    <div className="home-pane-footnote">
                      <span>本地规则先审 · 可选模型审查 · 可导出修订函 PDF</span>
                    </div>
                  </div>

                  <div className="home-stage-pane home-risk-pane">
                    <div className="home-risk-head">
                      <div>
                        <span className="home-risk-kicker">高风险 · 第五条</span>
                        <h3>结构及正常损耗<span className="home-nowrap">维修责任转嫁</span></h3>
                      </div>
                      <Badge tone="high">高风险</Badge>
                    </div>

                    <div className="home-risk-fields">
                      <article>
                        <span>为什么是风险</span>
                        <p>将房屋主体结构与正常使用自然损耗的维修费用全部约定由租客承担，容易引发退租争议。</p>
                      </article>
                      <article>
                        <span>依据与边界</span>
                        <p>第六条已约定因租客使用不当造成损坏的，按实际费用承担；第五条却把主体结构与自然损耗一并转嫁，建议按对等表述修订。</p>
                      </article>
                    </div>

                    <div className="home-risk-suggestion">
                      <div className="home-risk-suggestion-top">
                        <span>建议表述</span>
                        <button type="button" className="home-copy-btn" onClick={() => void copySuggestion()}>
                          {copiedSuggestion ? <Check size={13} /> : <Copy size={13} />}
                          {copiedSuggestion ? '已复制示例' : '复制建议表述'}
                        </button>
                      </div>
                      <p>{sampleSuggestionText}</p>
                    </div>

                    <div className="home-risk-evidence">
                      <span>应留证据</span>
                      <div className="home-chip-list">
                        <span>入住验收照片</span>
                        <span>报修沟通记录</span>
                        <span>维修费用凭证</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {activeRoute === 'evidence' && (
                <div className="home-stage-grid home-stage-evidence">
                  <div className="home-stage-pane">
                    <div className="home-pane-bar">
                      <span className="home-pane-label">
                        <Camera size={15} />
                        六大区域入住存证清单
                      </span>
                      <Badge tone="ok">必拍项已覆盖</Badge>
                    </div>
                    <div className="home-zone-grid">
                      {evidenceZones.map((zone) => (
                        <div className="home-zone-card" key={zone.area}>
                          <div className="home-zone-top">
                            <strong>{zone.area}</strong>
                            <Badge tone={zone.required ? 'ok' : 'neutral'}>
                              {zone.required ? '必拍已归档' : '已归档'}
                            </Badge>
                          </div>
                          <small className="home-zone-file">{zone.file}</small>
                          <p>{zone.note}</p>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="home-stage-pane home-chain-pane">
                    <div className="home-pane-bar">
                      <span className="home-pane-label">
                        <ShieldCheck size={15} />
                        归档校验记录与原件导出包
                      </span>
                    </div>
                    <div className="home-hash-list">
                      {archiveChecks.map((node) => (
                        <div className="home-hash-row" key={node.seq}>
                          <span className="home-hash-seq">{node.seq}</span>
                          <div className="home-hash-meta">
                            <strong>{node.zone} · {node.time}</strong>
                            <code>校验值 {node.digest}</code>
                          </div>
                        </div>
                      ))}
                    </div>
                    <div className="home-zip-card">
                      <div className="home-zip-head">
                        <FolderArchive size={16} />
                        <strong>导出存证包（ZIP）内容清单</strong>
                      </div>
                      <ul>
                        <li><code>originals/</code> 原始照片</li>
                        <li><code>存证清单.pdf</code> 区域缩略图与说明</li>
                        <li><code>manifest.json</code> 与校验清单</li>
                      </ul>
                    </div>
                  </div>
                </div>
              )}

              {activeRoute === 'deposit' && (
                <div className="home-stage-deposit">
                  <div className="home-deposit-banner">
                    <div>
                      <span className="home-banner-kicker">押金核算 · v1</span>
                      <div className="home-banner-range">
                        <small>参考返还区间</small>
                        <strong>{money(defaultRefundLow)} – {money(depositTotal)}</strong>
                      </div>
                    </div>
                    <div className="home-banner-formula">
                      <span>合同押金 <b>{money(depositTotal)}</b></span>
                      <i>−</i>
                      <span>计入参考扣减 <b>{money(sampleCase.claims.wall.amount)}</b></span>
                      <i>=</i>
                      <span>参考下限 <b>{money(defaultRefundLow)}</b></span>
                    </div>
                    <div className="home-banner-excluded">
                      <small>未计入扣减</small>
                      <strong>{money(sampleCase.claims.curtain.amount)}</strong>
                      <span>无明确依据不计入下限</span>
                    </div>
                  </div>

                  <div className="home-claim-compare">
                    <article className="home-claim-card">
                      <div className="home-claim-card-head">
                        <div>
                          <strong>{sampleCase.claims.wall.name}</strong>
                          <span>房东主张：{money(sampleCase.claims.wall.amount)}</span>
                        </div>
                        <Badge tone="medium">计入参考扣减</Badge>
                      </div>
                      <dl className="home-claim-detail">
                        <div>
                          <dt>合同依据</dt>
                          <dd>{sampleCase.claims.wall.clauseLabel}：{sampleCase.clauses.sixth}</dd>
                        </div>
                        <div>
                          <dt>关联存证</dt>
                          <dd>{sampleCase.claims.wall.evidence}</dd>
                        </div>
                      </dl>
                    </article>

                    <article className="home-claim-card is-excluded-card">
                      <div className="home-claim-card-head">
                        <div>
                          <strong>{sampleCase.claims.curtain.name}</strong>
                          <span>房东主张：{money(sampleCase.claims.curtain.amount)}</span>
                        </div>
                        <Badge tone="info">未计入扣减</Badge>
                      </div>
                      <dl className="home-claim-detail">
                        <div>
                          <dt>合同依据</dt>
                          <dd>未提供明确合同依据</dd>
                        </div>
                        <div>
                          <dt>关联存证</dt>
                          <dd>{sampleCase.claims.curtain.evidence}</dd>
                        </div>
                      </dl>
                    </article>
                  </div>
                </div>
              )}

              {activeRoute === 'dispute' && (
                <div className="home-stage-dispute">
                  <div className="home-dispute-channels">
                    {(['12315', 'mediation', 'small-claims'] as DisputeChannelId[]).map((channelId) => (
                      <button
                        key={channelId}
                        type="button"
                        className={`home-channel-pill ${tourChannel === channelId ? 'is-active' : ''}`}
                        onClick={() => setTourChannel(channelId)}
                      >
                        <strong>{channelMeta[channelId].name}</strong>
                        <small>{channelMeta[channelId].target}</small>
                      </button>
                    ))}
                  </div>

                  <div className="home-stage-grid home-stage-dispute-body">
                    <div className="home-stage-pane">
                      <div className="home-pane-bar">
                        <span className="home-pane-label">
                          <Scale size={15} />
                          文书结构预览 · {channelMeta[tourChannel].name}
                        </span>
                        <Badge tone="ok">已锁定核算 v1</Badge>
                      </div>
                      <div className="home-doc-preview">
                        <h4>{channelMeta[tourChannel].docTitle}</h4>
                        <p className="home-doc-para">
                          <strong>事实与主张对照：</strong>退租时出租方提出两项扣款主张：
                          （1）{sampleCase.claims.wall.name} {money(sampleCase.claims.wall.amount)}，依据{sampleCase.claims.wall.clauseLabel}与客厅存证，已请求出租方提供实际维修票据；
                          （2）{sampleCase.claims.curtain.name} {money(sampleCase.claims.curtain.amount)}，因缺少明确合同依据与对应存证，暂未计入参考扣减。
                        </p>
                        <p className="home-doc-para">
                          <strong>参考请求方向：</strong>{channelMeta[tourChannel].requestSummary}
                        </p>
                        <div className="home-doc-exports">
                          <span className="home-export-tag is-primary">
                            <Download size={14} />
                            正文版 PDF（纯陈述与证据目录，用于提交）
                          </span>
                          <span className="home-export-tag">
                            <Download size={14} />
                            完整版 PDF（附核对数据，供本人自查）
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="home-stage-pane">
                      <div className="home-pane-bar">
                        <span className="home-pane-label">所需材料清单与事实时间线</span>
                      </div>
                      <ul className="home-req-list">
                        <li><span>租赁合同</span><Badge tone="ok">已具备</Badge></li>
                        <li><span>押金核算表 v1</span><Badge tone="ok">已具备</Badge></li>
                        <li><span>入住存证包</span><Badge tone="ok">已具备</Badge></li>
                        {channelMeta[tourChannel].selfPrepare.map((item) => (
                          <li key={item}>
                            <span>{item}</span>
                            <Badge tone="medium">需自行准备</Badge>
                          </li>
                        ))}
                      </ul>
                      <p className="home-timeline-note">
                        退租交接、沟通催告等事实单独排成时间线，与系统操作记录分开展示，文书更清爽。
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Supporting workbench modules */}
            <div className="home-support-line" aria-label="配套工作台模块">
              <span><strong>案件总览</strong>进度、缺口与下一步</span>
              <span><strong>人工交接</strong>复杂争议按需申请顾问复核</span>
              <span><strong>授权与数据</strong>授权记录、导出与删除</span>
            </div>
          </div>
        </section>

        {/* 4. Interactive Sample Case Walkthrough */}
        <section id="case-walkthrough" className="home-section home-walkthrough-section">
          <div className="home-container">
            <header className="home-section-head">
              <div className="home-head-badges">
                <span className="home-sample-tag">示例案件</span>
              </div>
              <h2>
                交互推演：<span className="home-nowrap">{sampleCase.shortName} ·</span>{' '}
                <span className="home-nowrap">{sampleCase.period}</span>
              </h2>
              <p>
                切换两项房东主张的依据与存证状态，看看参考返还区间如何变化。
              </p>
            </header>

            <div className="home-walkthrough-grid">
              <div className="home-walkthrough-controls">
                <div className="home-walkthrough-top">
                  <div>
                    <small>示例案件</small>
                    <h3>{sampleCase.title}</h3>
                  </div>
                  <div className="home-walkthrough-deposit">
                    <small>合同押金</small>
                    <strong>{money(depositTotal)}</strong>
                  </div>
                </div>

                <div className="home-interactive-claim">
                  <div className="home-interactive-claim-head">
                    <div>
                      <strong>主张 01：{sampleCase.claims.wall.name}</strong>
                      <span>主张金额 {money(sampleCase.claims.wall.amount)}</span>
                    </div>
                    <Badge tone={wallClaimSupported ? 'medium' : 'info'}>
                      {wallClaimSupported ? '计入参考扣减' : '未计入扣减'}
                    </Badge>
                  </div>
                  <div className="home-toggle-group" role="group" aria-label="墙面修复费依据状态">
                    <button
                      type="button"
                      className={wallClaimSupported ? 'is-selected' : ''}
                      onClick={() => setWallClaimSupported(true)}
                    >
                      示例默认：{sampleCase.claims.wall.clauseLabel} + 客厅存证
                    </button>
                    <button
                      type="button"
                      className={!wallClaimSupported ? 'is-selected' : ''}
                      onClick={() => setWallClaimSupported(false)}
                    >
                      假设：属自然损耗，不应扣减
                    </button>
                  </div>
                </div>

                <div className="home-interactive-claim">
                  <div className="home-interactive-claim-head">
                    <div>
                      <strong>主张 02：{sampleCase.claims.curtain.name}</strong>
                      <span>主张金额 {money(sampleCase.claims.curtain.amount)}</span>
                    </div>
                    <Badge tone={curtainClaimSupported ? 'medium' : 'info'}>
                      {curtainClaimSupported ? '计入参考扣减' : '未计入扣减'}
                    </Badge>
                  </div>
                  <div className="home-toggle-group" role="group" aria-label="窗帘清洗费依据状态">
                    <button
                      type="button"
                      className={!curtainClaimSupported ? 'is-selected' : ''}
                      onClick={() => setCurtainClaimSupported(false)}
                    >
                      示例默认：缺乏合同依据与退租存证
                    </button>
                    <button
                      type="button"
                      className={curtainClaimSupported ? 'is-selected' : ''}
                      onClick={() => setCurtainClaimSupported(true)}
                    >
                      假设：合同明确约定且有退租对照
                    </button>
                  </div>
                </div>

                {!walkthroughStats.isDefault && (
                  <button
                    type="button"
                    className="home-reset-demo"
                    onClick={() => {
                      setWallClaimSupported(true)
                      setCurtainClaimSupported(false)
                    }}
                  >
                    <RotateCcw size={14} />
                    恢复默认示例（{money(defaultRefundLow)} – {money(depositTotal)}）
                  </button>
                )}
              </div>

              <div className="home-walkthrough-output">
                <div className="home-live-ledger">
                  <div className="home-live-ledger-head">
                    <span>参考返还区间（{walkthroughStats.isDefault ? '示例默认' : '假设调整后'}）</span>
                    <strong>
                      {money(walkthroughStats.refundLow)} – {money(walkthroughStats.refundHigh)}
                    </strong>
                  </div>
                  <div className="home-live-breakdown">
                    <div>
                      <small>合同押金</small>
                      <b>{money(depositTotal)}</b>
                    </div>
                    <div>
                      <small>计入参考扣减</small>
                      <b>{money(walkthroughStats.includedDeduction)}</b>
                    </div>
                    <div>
                      <small>未计入扣减</small>
                      <b>{money(walkthroughStats.excludedAmount)}</b>
                    </div>
                  </div>
                  <p className="home-live-explain">
                    算式：{money(depositTotal)} − {money(walkthroughStats.includedDeduction)} = 参考下限 {money(walkthroughStats.refundLow)}。
                    {walkthroughStats.excludedAmount > 0 && (
                      <>
                        {' '}未计入扣减项（{money(walkthroughStats.excludedAmount)}）：{walkthroughStats.excludedReasons.join('；')}，未计入参考下限，单独列示。
                      </>
                    )}
                  </p>
                </div>

                <div className="home-live-channel-box">
                  <div className="home-live-channel-head">
                    <span>对应争议材料通道</span>
                    <div className="home-live-channel-tabs">
                      {(['12315', 'mediation', 'small-claims'] as DisputeChannelId[]).map((channelId) => (
                        <button
                          key={channelId}
                          type="button"
                          className={walkthroughChannel === channelId ? 'is-active' : ''}
                          onClick={() => setWalkthroughChannel(channelId)}
                        >
                          {channelMeta[channelId].name}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="home-live-channel-detail">
                    <strong>{channelMeta[walkthroughChannel].docTitle}</strong>
                    <p>{channelMeta[walkthroughChannel].requestSummary}</p>
                    <div className="home-live-channel-meta">
                      <span>随文书生成：证据目录 · 事实时间线 · 自查附页</span>
                    </div>
                  </div>
                </div>

                <div className="home-walkthrough-cta">
                  <span>在工作台内可新建自己的案件，或从示例案件开始</span>
                  <Button onClick={primaryAction}>
                    {authenticatedUser ? '进入工作台体验' : '注册并试用工作台'}
                    <ArrowRight size={15} />
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* 5. Editorial Photography & Lifecycle */}
        <section id="lifecycle" className="home-section">
          <div className="home-container">
            <header className="home-section-head">
              <span className="home-eyebrow">
                <span className="home-eyebrow-seal" aria-hidden="true" />
                贯穿租期的三个时刻
              </span>
              <h2>从落笔签约到退租交接，留好底稿比事后<span className="home-nowrap">争辩更省心</span></h2>
            </header>

            <div className="home-photo-grid">
              <article className="home-photo-card">
                <div className="home-photo-frame">
                  <img
                    src="/media/review-signing.jpg"
                    alt="签字审查租赁文件"
                    loading="lazy"
                  />
                </div>
                <div className="home-photo-copy">
                  <span className="home-photo-step">签约前 · 合同审查</span>
                  <h3>先划出不对等条款，再决定怎么谈</h3>
                  <p>
                    把维修责任、自动续租、单方增费和押金返还约定一一标出，附带可复制的建议表述与修订函，签约前就能心里有数。
                  </p>
                </div>
              </article>

              <article className="home-photo-card">
                <div className="home-photo-frame">
                  <img
                    src="/media/materials-review.jpg"
                    alt="整理案件卷宗与争议材料"
                    loading="lazy"
                  />
                </div>
                <div className="home-photo-copy">
                  <span className="home-photo-step">退租争议期 · 证据与文书</span>
                  <h3>散落证据排进时间线，正文与自查<span className="home-nowrap">分离</span></h3>
                  <p>
                    入住时的照片原件、合同条款与退租扣款主张放进同一卷宗，按 12315 投诉、人民调解或小额诉讼通道组装材料，正文清爽、附录供自查。
                  </p>
                </div>
              </article>

              <article className="home-photo-card">
                <div className="home-photo-frame">
                  <img
                    src="/media/advisor-handover.jpg"
                    alt="交接钥匙与人工复核协作"
                    loading="lazy"
                  />
                </div>
                <div className="home-photo-copy">
                  <span className="home-photo-step">需要复核时 · 人工交接</span>
                  <h3>把具体案件授权给顾问，意见归你<span className="home-nowrap">决定</span></h3>
                  <p>
                    遇到大额押金争议或已进入诉讼仲裁时，可填写复核诉求发起人工交接；顾问仅在获权案件内查看并回填意见，是否采纳仍由租客自己确认。
                  </p>
                </div>
              </article>
            </div>
          </div>
        </section>

        {/* 6. Deep Navy Privacy & Optional AI */}
        <section id="boundaries" className="home-navy-band">
          <div className="home-navy-rings" aria-hidden="true" />
          <div className="home-container home-navy-inner">
            <header className="home-navy-head">
              <span className="home-eyebrow is-dark">
                <Lock size={13} />
                隐私与数据
              </span>
              <h2>本地先审，模型可选；<span className="home-nowrap">每一步都由你确认</span></h2>
              <p>
                合同和住址都属于个人资料。租安默认在本地完成合同解析、规则核对与归档校验；需要模型辅助时，先由你预览、勾选，再决定是否发送。
              </p>
            </header>

            <div className="home-promise-grid">
              <article className="home-promise-card">
                <span className="home-promise-icon" aria-hidden="true"><ShieldCheck size={20} /></span>
                <h3>不用模型，也能走完全流程</h3>
                <p>合同风险提示、入住归档、押金核算和材料整理都在本地完成；模型只是可选的辅助。</p>
              </article>
              <article className="home-promise-card">
                <span className="home-promise-icon" aria-hidden="true"><ScanLine size={20} /></span>
                <h3>发送前，先看清楚再同意</h3>
                <p>需要模型审查时，先展示处理过的条文，你可以逐段排除敏感信息，再单独勾选同意。</p>
              </article>
              <article className="home-promise-card">
                <span className="home-promise-icon" aria-hidden="true"><FolderArchive size={20} /></span>
                <h3>数据随时可导出、可删除</h3>
                <p>在授权与数据页导出个人数据与原件包；再次输入密码核验后，可删除账号级案件数据。</p>
              </article>
            </div>

            <details className="home-tech-details">
              <summary>
                <span>技术细节：模型审查前的三道控制与授权边界</span>
                <ChevronDown size={16} className="home-tech-chevron" />
              </summary>
              <div className="home-tech-body">
                <div className="home-tech-col">
                  <h3>模型审查前的三道控制</h3>
                  <ol className="home-ai-steps">
                    <li>
                      <span>01</span>
                      <div>
                        <strong>本地规则先行，无需模型也可完成</strong>
                        <p>上传合同后先完成文字提取、规则匹配与字段核对；不开启模型审查，条文不会离开本地服务。</p>
                      </div>
                    </li>
                    <li>
                      <span>02</span>
                      <div>
                        <strong>预览处理后的条文，逐段排除敏感信息</strong>
                        <p>姓名、地址、金额与日期先做替换；预览时可手动取消勾选仍含隐私的段落，原文件、账号和案件号不随条文发送。</p>
                      </div>
                    </li>
                    <li>
                      <span>03</span>
                      <div>
                        <strong>单独勾选同意后再发送</strong>
                        <p>明确告知接收方与发送范围，未勾选专项同意前发送按钮保持禁用。</p>
                      </div>
                    </li>
                  </ol>
                </div>
                <div className="home-tech-col">
                  <h3>四层授权边界</h3>
                  <div className="home-auth-levels">
                    <div className="home-auth-level">
                      <span className="level-tag">仅建议</span>
                      <p>展示风险说明、依据边界、建议表述和参考返还区间，不改变业务状态。</p>
                    </div>
                    <div className="home-auth-level">
                      <span className="level-tag">确认后执行</span>
                      <p>发送条文、确认押金核算、导出争议材料、采纳顾问意见，须由本人确认。</p>
                    </div>
                    <div className="home-auth-level">
                      <span className="level-tag">自动处理</span>
                      <p>合同解析、规则匹配、归档校验与站内提醒由系统在本地自动完成。</p>
                    </div>
                    <div className="home-auth-level is-yours">
                      <span className="level-tag">由你决定</span>
                      <p>提交、签署与是否采纳，都由你决定；租安只负责整理与提示。</p>
                    </div>
                  </div>
                </div>
              </div>
            </details>

            <div className="home-sovereignty-bar">
              <div className="home-sovereignty-copy">
                <CheckCircle2 size={18} />
                <span>
                  <strong>在「授权与数据」页：</strong>
                  可以查看每一次授权与操作记录，导出个人数据和原件包，也可以删除账号级案件数据。
                </span>
              </div>
              <Button variant="secondary" className="home-navy-btn" onClick={authorityAction}>
                {authenticatedUser ? (canOpenAuthority ? '进入授权与数据' : '进入工作台') : '注册并管理你的案件'}
              </Button>
            </div>
          </div>
        </section>

        {/* 7. FAQ */}
        <section id="faq" className="home-section">
          <div className="home-container home-faq-wrap">
            <header className="home-section-head">
              <span className="home-eyebrow">
                <span className="home-eyebrow-seal" aria-hidden="true" />
                常见疑问
              </span>
              <h2>使用租安前，你可能想确认的几件事</h2>
            </header>

            <div className="home-faq-list">
              {faqItems.map((item, index) => {
                const isOpen = openFaq === index
                return (
                  <div className={`home-faq-item ${isOpen ? 'is-open' : ''}`} key={item.q}>
                    <button
                      type="button"
                      className="home-faq-trigger"
                      aria-expanded={isOpen}
                      onClick={() => setOpenFaq(isOpen ? null : index)}
                    >
                      <span>{item.q}</span>
                      <ChevronDown size={18} className="home-faq-chevron" />
                    </button>
                    {isOpen && <div className="home-faq-body">{item.a}</div>}
                  </div>
                )
              })}
            </div>
          </div>
        </section>

        {/* 8. Final Archival CTA */}
        <section className="home-section home-closing-section">
          <div className="home-container">
            <div className="home-closing-card">
              <BrandMark size={52} />
              <h2>为租住过程留一份清楚、可回查的案卷。</h2>
              <p>
                无论是正准备签下的第一份租约，还是退租时的押金扣款清单，都可以先用本地规则理顺每一条依据与证据。
              </p>
              <div className="home-closing-actions">
                <Button className="home-cta-primary" onClick={primaryAction}>
                  {authenticatedUser ? '回到工作台' : '免费注册租客账号'}
                  <ArrowRight size={16} />
                </Button>
                {showSecondaryCta && (
                  <Button variant="secondary" onClick={secondaryAction}>
                    {authenticatedUser ? secondaryLabel : '登录已有账号'}
                  </Button>
                )}
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="home-footer">
        <div className="home-container home-footer-inner">
          <div className="home-footer-brand">
            <div className="home-brand">
              <BrandMark size={34} />
              <span className="home-brand-text">
                <strong>租安</strong>
                <small>LeaseGuard</small>
              </span>
            </div>
            <p>面向个人住宅租客的证据与押金核算工作台。</p>
          </div>

          <div className="home-footer-links">
            <div>
              <strong>页面导览</strong>
              <button type="button" onClick={() => jumpTo('workflow-tour')}>四条业务线路</button>
              <button type="button" onClick={() => jumpTo('case-walkthrough')}>张江一居室示例</button>
              <button type="button" onClick={() => jumpTo('boundaries')}>隐私与数据</button>
              <button type="button" onClick={() => jumpTo('faq')}>常见疑问</button>
            </div>
            <div>
              <strong>工作台入口</strong>
              {authenticatedUser ? (
                <>
                  <button type="button" onClick={() => openWorkspace('default')}>进入工作台</button>
                  {canOpenCaseList && (
                    <button type="button" onClick={() => openWorkspace('cases')}>查看案件列表</button>
                  )}
                  {canOpenAuthority && (
                    <button type="button" onClick={() => openWorkspace('authority')}>授权与数据</button>
                  )}
                </>
              ) : (
                <>
                  <button type="button" onClick={() => onNavigateAuth('login')}>登录工作台</button>
                  <button type="button" onClick={() => onNavigateAuth('register')}>注册租客账号</button>
                </>
              )}
            </div>
          </div>
        </div>

        <div className="home-container home-footer-bottom">
          <p>© 2026 租安 LeaseGuard · 面向个人住宅租客的证据与押金核算工作台</p>
        </div>
      </footer>
    </div>
  )
}
