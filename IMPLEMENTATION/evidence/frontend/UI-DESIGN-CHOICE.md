# 前端设计选型决策（2026-12-20）

## 决策

**采用 `shadcn/ui`（Radix 无障碍底座 + Tailwind CSS）作为 Part III 前端原型的设计系统**；
页面结构与交互参照 **Documenso**（开源 DocuSign 替代品，Next.js + Tailwind + shadcn 同栈）的文档 / 签署 / 审计界面。

两类资产都只借「视觉语言与交互模式」，不复制代码、不搬品牌资产（Documenso 为 AGPL，仅作设计参照）。

## 为什么是它

| 维度 | shadcn/ui | 说明 |
|---|---|---|
| 视觉质量 | 现代、克制、留白足、层级清晰 | 2025–2026 React 生态的事实标准之一，演示观感最好 |
| 无障碍 | Radix 底座：焦点管理、键盘、ARIA 到位 | 直接满足本项目 WCAG 2.2 AA、焦点可见、44px 点击区要求 |
| 可拥有 | 组件是「复制进仓库」的源码，不是黑盒依赖 | 可改；无版本锁定；与现有 React 18 + Vite 完全兼容 |
| 上手成本 | Tailwind v4 + `npx shadcn init`，半天内可跑 | 组件按需装（约 10 个），不引入整套 UI 库 |
| 业务贴合 | Blocks 里有用户表单、仪表盘、空状态、表格版式 | 三页（审查 / 核算 / 材料）都能直接套 |

**Documenso 作为页面参考**：它的「文档 + 字段 + 状态 + 审计」和我们的「合同 + 风险卡 + 确认 + 导出」同构，
可以直接看它怎么做文档页、签署页、状态页的布局与状态表达。

## 备选与取舍

| 备选 | 优点 | 不选的原因 |
|---|---|---|
| Ant Design 5 | 中文文档、表格表单极快、团队熟 | 视觉偏企业后台 / 模板感，不够「优质设计」；主题化要改 token，工作量不小 |
| Arco Design | 字节系，中文友好、模板齐全 | 同上：企业后台观感；Pro 模板是仪表盘，与 workflow 不匹配 |
| Mantine | 组件全、开箱即可用、无障碍不错 | 设计语言自成一派、品牌感弱；现有手写 CSS 一样要重写；没有现成「文档 / 合同」类页面参考 |
| Untitled UI | Figma 组件库，非常全面 | 是设计稿而非代码，转 React 要手工，时间不够 |
| Tailwind Plus / Catalyst | 官方高质量模板 | 付费；而且我们只需要少量版式 |
| 现成后台模板（TailAdmin 等） | 开箱好看、便宜 | 版式是 dashboard / CRUD，与「审查 → 核算 → 材料」的流程不匹配，改起来比自己搭更慢 |
| 继续用 LeaseLine（Part II 内部设计） | 已有完整 10 屏与交互 | 本次要求用「网上已有的优质设计」；但 **LeaseLine 的业务交互（A1 闸机、追溯条、等级双编码）要作为行为需求保留** |

## 代价与风险

1. **要引入 Tailwind**（改 `vite.config.ts`、加 `index.css`），约半天；期间与现有 `style.css` 并存，迁完再删旧。
2. **组件量要控制**：只装用到的 ~10 个（Button / Card / Badge / Table / Checkbox / Alert / Tabs / Input / Textarea / Dialog / ScrollArea）。
3. **现有 Playwright 测试依赖 role 与文案、不依赖类名**（`getByRole`、`getByText`、`blockquote`），迁移视觉风险低；
   但 `blockquote` 选择器要保留语义元素，或同步改测试。
4. **不要一次全改**：先迁一页（审查页）做样张，跑通 build + 两套测试再迁另外两页。

## 落地步骤（MVP）

```sh
cd IMPLEMENTATION/web
npm i -D tailwindcss @tailwindcss/vite          # Tailwind v4 + Vite 插件
# vite.config.ts 加 tailwindcss() 插件；src/index.css 写 @import "tailwindcss";
npx shadcn@latest init                          # 生成 components.json、src/lib/utils.ts、CSS 变量
npx shadcn@latest add button card badge table checkbox alert tabs input textarea dialog scroll-area
```

页面套用顺序：

| 页面 | 版式参考 | 对应 shadcn 组件 |
|---|---|---|
| 审查页 | 左 60% 合同正文 + 右 40% 风险卡列表（Documenso 文档页 / Spellbook 行内高亮） | Card、Badge、Separator、ScrollArea、Textarea、Button |
| 核算与补证页 | 逐项表 + 区间条 + 补证对照卡（Stripe disputes / RentCheck 并排） | Table、Card、Tabs、Checkbox、Alert |
| 材料与确认页 | 三段状态条 + 逐项勾选 + 预览（DocuSign envelope status） | Tabs、Checkbox、Button、Alert、ScrollArea |

## 验收

- `npm --prefix web run build`、`test:frontend`、`e2e`、`uv run --locked python scripts/isolated.py frontend` 全绿；
- 1440 与 375 无横向滚动；对比度 ≥4.5:1；主按钮 ≥44px；焦点可见；
- 页面文案、数字、接口调用与现有一致（视觉改版不改业务逻辑）。

## 记录

- 决策人：彭浩（前端）· 2026-12-20
- 相关：[UI-REFERENCES.md](../../web/UI-REFERENCES.md)、[PLAN.md](PLAN.md)
- 状态：**已选定，待落地**（是否引入 Tailwind 待团队确认）
