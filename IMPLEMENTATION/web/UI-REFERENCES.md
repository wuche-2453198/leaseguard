# 前端界面参考清单（Part III · LeaseGuard）

> 目的：给「审查 / 核算与补证 / 材料与确认导出」三页找**可直接看、可对照的成品**。
> 用法：只借「信息层级、交互模式、状态表达、版式节奏」，**不搬 logo、配色、文案与截图**。
> 来源：2026-12 全网检索（产品官网、帮助中心、开源仓库、灵感图库）。
> **2026-12-20 已选定：`shadcn/ui` 作设计系统 + `Documenso` 作页面参考**，见 [UI-DESIGN-CHOICE.md](../evidence/frontend/UI-DESIGN-CHOICE.md)。

---

## 0. 先对齐我们三页要解决什么

| 页面 | 核心任务 | 最该看哪一类 |
|---|---|---|
| 审查页 | 合同正文 → 逐条风险卡，每条带**原句引用 + 依据 + 规则版本** | 合同审查 / 文档批注类 |
| 核算与补证页 | 三笔扣款、上下限区间、**补证后旧确认失效** | 争议/证据提交、验房对照类 |
| 材料与确认导出 | 版本、逐项勾选、**过期响应停用旧按钮**、下载 | 签署流程、版本历史、错误恢复 |

---

## 1. 同域成品（合同 / 法务 / 押金 / 租房）

### 1.1 合同审查与生命周期

| 成品 | 链接 | 为什么值得看 | 可借鉴到 |
|---|---|---|---|
| **Spellbook** | [spellbook.legal](https://spellbook.legal/learn/best-contract-drafting-software) | Word 插件里的条款审查：行内高亮 + 侧栏建议改写 | 审查页「原句 → 建议」的呈现方式 |
| **Luminance** | [luminance.com](https://luminance.com/press-releases/luminance-launches-new-legal-ai-with-institutional-memory-addressing-enterprise-amnesia-and-giving-legal-teams-30-of-their-time-back) | AI 合同审查的成熟产品形态，风险可解释、可追责 | 风险卡的措辞与依据展示 |
| **Ironclad** | [Dashboard / Workflow 概览](https://support.ironcladapp.com/hc/en-us/articles/30794550432151-Ironclad-s-New-Dashboard-and-Workflow-Page-Overview-April-2025-Release) · [Repository 视图](https://support.ironcladapp.com/en-us/articles/18171056-the-repository-dashboard-views) | CLM 的成熟后台：审批流、版本、责任人、仪表盘 | 材料页的版本/状态/责任人布局 |
| **Juro** | [juro.com](https://juro.com/learn/online-contracts) | 合同协作编辑器，字段与正文双栏、审批流清晰 | 审查页双栏布局（正文 + 侧栏） |
| **Contractbook** | [Mobbin 截图](https://mobbin.com/explore/screens/000dc494-ea73-45d1-a7c6-8c2c102430a5) | 有现成真实截图可看（选模板/流程页） | 引导式流程、空状态 |
| **DocuSign** | [docusign.com](https://www.docusign.com/) | 签署流程与审计轨迹的行业标准 | 材料页的「待确认 → 已确认 → 可下载」状态链条 |
| **Documenso**（开源 DocuSign 替代） | [GitHub](https://github.com/documenso/documenso) | 现代文档 / 签署 / 审计界面，Next.js + Tailwind + shadcn 同栈 | **本次选定的页面参考**：文档页、状态页、审计列表 |
| **e签宝 / 法大大** | [esign.cn](https://www.esign.cn/) · [fadada.com](https://www.fadada.com/) | 国内电子签署与存证，中文用户认知一致 | 存证、时间戳、签署记录的中文表达 |
| **contract-review（开源）** | [xiaodingfeng/contract-review-v2](https://github.com/xiaodingfeng/contract-review-v2) | **中文「合同上传 → AI 预分析 → 审查点 → 在线预览」全链路**，可本地跑起来看界面 | 最贴近国内场景的整站参考，可直接对照审查页 |
| **AI-Legal-Contract-Management**（开源） | [GitHub](https://github.com/rahulcodes18/AI-Legal-Contract-Management-System) | 上传/审查/修改/版本/审批/角色权限的完整 CRUD 结构 | 材料与版本管理的字段结构 |

### 1.2 租房 / 验房 / 押金

| 成品 | 链接 | 为什么值得看 | 可借鉴到 |
|---|---|---|---|
| **RentCheck** | [并排验房对照（官方帮助）](https://help.getrentcheck.com/en/articles/15636531-side-by-side-inspection-comparison-is-now-even-better) · [租客自助验房](https://getrentcheck.webflow.io/blog/why-property-managers-are-switching-to-resident-led-inspections) | **入住照 vs 退租照并排对比**，正是我们「补录旧照 → 重算」的场景 | 补证页的证据对照卡、缺证据提示 |
| **Zillow Rental Manager** | [zillow.com/rental-manager](https://www.zillow.com/rental-manager/) | 房东/租客双端，申请与押金流程 | 租客待办的呈现方式 |
| **Avail** | [avail.co](https://www.avail.co/) | 租客端合同、支付、维修的清爽流程 | 移动端 375px 的排版节奏 |
| **TurboTenant** | [turbotenant.com](https://www.turbotenant.com/) | 租客端表单与进度 | 表单校验与错误提示 |
| **贝壳 / 自如** | [ke.com](https://www.ke.com/) · [ziroom.com](https://www.ziroom.com/) | 国内租房合同与账单界面，中文习惯最贴近 | 金额、月份、押金的表达方式 |

### 1.3 文档批注与修订（审查页的「原句 + 解释」）

| 成品 | 链接 | 为什么值得看 |
|---|---|---|
| **飞书文档「修订模式」** | [官方介绍](https://www.feishu.cn/content/feishu-documents-new-revision-mode-meet-professional-needs-boost-collaboration-efficiency) | 修订痕迹、建议模式、接受/拒绝的成熟交互——审查页的「采纳/忽略/待核」可直接对应 |
| **Notion** | [notion.so](https://www.notion.so/) | 块级批注、粘贴、版本历史 |
| **Google Docs** | [docs.google.com](https://docs.google.com/) | 建议模式与评论线程 |

---

## 2. 视觉与状态表达标杆（不碰合同也能学）

| 成品 | 链接 | 该学什么 | 对应用途 |
|---|---|---|---|
| **Linear** | [linear.app](https://linear.app/) | 列表密度、状态徽标、键盘操作、克制动效 | 风险清单的密度与状态色 |
| **Stripe Dashboard** | [stripe.com](https://stripe.com/) | 争议（disputes）与证据提交清单、金额条目的清晰度 | 三笔扣款与证据缺口 |
| **Vercel · Geist** | [vercel.com/geist](https://vercel.com/geist) | design tokens、排版、间距、细线分隔 | 定义你们自己的 token（已有 A 薄荷雾） |
| **Mercury / Ramp** | [mercury.com](https://mercury.com/) · [ramp.com](https://ramp.com/) | 财务后台的克制冷调，金额与状态的层级 | 核算页的视觉基调 |
| **Plane（开源）** | [plane.so](https://plane.so/) | 开源、可本地跑，状态机与看板表达 | 版本/状态流转的参考实现 |
| **Dub（开源）** | [dub.co](https://dub.co/) | 干净的后台仪表盘：空状态、切换、错误恢复 | 恢复路径、过期提示 |

---

## 3. 可直接跑 / 可直接改的开源成品与组件

| 项目 | 链接 | 用途 |
|---|---|---|
| **shadcn/ui** + **blocks** | [ui.shadcn.com](https://ui.shadcn.com/) · [blocks](https://ui.shadcn.com/blocks) | 复制即用的页面区块（表格/卡片/表单），和现有 React 栈匹配 |
| **Tremor** | [tremor.so](https://tremor.so/) | 仪表盘图表与数字卡片，核算明细可用 |
| **Untitled UI** | [untitledui.com](https://www.untitledui.com/) | 大型 Figma 组件库（有免费版），控件覆盖全 |
| **Ant Design Pro / Arco Pro / Semi** | [pro.ant.design](https://pro.ant.design/) · [arco.design](https://arco.design/) | 中文后台模板，表单与表格规范 |
| **GOV.UK Design System** | [design-system.service.gov.uk](https://design-system.service.gov.uk/) | **错误摘要、表单校验、无障碍**的权威规范（本项目有 WCAG 2.2 AA 要求） |
| **SaaS 前端设计 skill** | [cloudflare/vibesdk SKILL.md](https://github.com/cloudflare/vibesdk/blob/32c9e429cd2712ea5959a89f65ae434162b89229/worker/agents/think/skills/frontend-design-saas/SKILL.md) | 一份可复用的「SaaS 前端设计」提示词/规范，写代码时可直接喂给 AI |
| **SaaS 区块套件** | [saas-blocks-kit](https://github.com/SekmenAhmet/saas-blocks-kit) | Next.js + shadcn/ui + Tailwind 的成品区块 |
| **设计灵感清单（60+）** | [design-inspiration.md](https://github.com/marcusquinn/aidevops/blob/main/.agents/tools/design/design-inspiration.md) | 一张表看完 60+ 设计资源站 |

---

## 4. 灵感图库（看「成品截图」最快）

| 站点 | 链接 | 适合看什么 |
|---|---|---|
| **Mobbin** | [mobbin.com](https://mobbin.com/) | 真实 App/Web 截图流，按流程组织；搜「Contractbook」「legal」有现成案例 |
| **Page Flows** | [pageflows.com](https://pageflows.com/) | 录制真实产品完整操作流（注册→确认→下载） |
| **Refero** | [refero.design](https://refero.design/) | 按页面类型、按公司筛截图 |
| **Land-book** | [land-book.com](https://land-book.com/) | 落地页/营销页版式 |
| **UI Sources** | [uisources.com](https://www.uisources.com/) | SaaS 界面与交互模式 |
| **Awwwards / Dribbble** | [awwwards.com](https://www.awwwards.com/) · [dribbble.com](https://dribbble.com/) | 视觉前沿；**Dribbble 多是提案图，慎当「成品」用** |
| **2026 B2B 仪表盘趋势** | [tekural.com](https://www.tekural.com/lab/b2b-saas-dashboard-ui-trends-2026) | 高密度仪表盘的布局趋势分析 |

---

## 5. 对 LeaseGuard 三页的具体抄法

### 审查页（对应 UC-02/03）

- 布局：**左 60% 合同正文 + 右 40% 风险卡列表**（参考 Juro / Spellbook 双栏）。
- 每条风险卡固定五件套：**严重度徽标 · 触发原句（高亮）· 规则版本 · 依据（条号）· 操作（采纳/忽略/待核）**。
- 原句引用要能「点卡片 → 滚到正文并高亮」（参考 Linear 的 issue ↔ 源码链接）。
- 缺押金等输入缺失时：**保留审查结果、禁用计算、给重新输入入口**（错误摘要模式，参考 GOV.UK）。
- 待复核不能显示成「无风险」——用不同的中性状态色 + 文案区分（参考 Linear 状态徽标）。

### 核算与补证页（对应 UC-06/08/09/10）

- 三笔扣款做成**逐项表**：主张金额 / 支持程度 / 上下限 / 当前依据；底部给区间条 `4,200–5,000`。
- 补证动作做成**并排对照卡**：左「入住旧照」右「退租现状」（参考 RentCheck 的 side-by-side）。
- 补证后**旧确认立即置灰并出现横幅**：「已补证，需重算并重新确认」+ 主按钮「去重算」。
- 工具：表格/数字卡片可直接用 Tremor 或 shadcn/ui 的 Table/Alert。

### 材料与确认导出页（对应 UC-11 等）

- 三段状态条：**当前核算版本 → 逐项勾选 → 可下载**（参考 DocuSign 的 envelope status）。
- 每项确认显示「绑定的内容 + 去向」；**内容一变，确认即失效**（参考 Stripe 的 evidence 清单）。
- 过期响应：**停用旧按钮 + 横幅说明原因 + 刷新案件**（参考 Dub / GOV.UK 错误的恢复路径）。
- 移动 375px：卡片纵向堆叠、主按钮 44px（参考 Avail 的移动端节奏）。

---

## 6. 使用纪律

1. **只借模式，不搬资产**：logo、图标、插画、文案、配色一律自己来。
2. **Dribbble / Behance 多数是提案图**，交互未必成立——优先看真实可用的产品与开源实现。
3. 每个借鉴点记一句「借了什么 / 用在哪页」，写进 `IMPLEMENTATION/evidence/frontend/`，后续写 AI 反思与走查时能对上。
4. 涉及 WCAG 2.2 AA（对比度 ≥4.5:1、控件 ≥44px、焦点可见）时，以 GOV.UK Design System 与 WCAG 原文为准。
