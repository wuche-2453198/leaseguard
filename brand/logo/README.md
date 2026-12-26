# 租安 LeaseGuard · 标识概念 Logo Concept

> 概念稿 v1 · 2026-10-23 · 生图：gpt-image-2.5-flare（image generation）
> 用途：品牌探索 / SRS 原型与仓库展示；**未做矢量重绘，不作为正式商标使用**。

## 1. 概念：页面之盾 Page Shield

- **构成**：一张合同页 + 折角 → 外轮廓自然形成盾牌；下半部负空间是勾形，表示「已核验、可主张」。
- **为什么是它**：产品交付物是合同、证据、对账与争议材料；盾=保护，页=合同/证据，勾=核验完成。三个含义压在一个可 16px 识别的实心形里。
- **视觉纪律**：纯 ink/paper 两级、无渐变/投影/描边；与 UI 设计系统（shadcn monochrome，`#0A0A0A` / `#FFFFFF` / `#F5F5F5`）同源。朱红 `#E7000B` 是系统中的破坏色，**不进入 logo**。
- **字标**：「租安 LeaseGuard」几何无衬线、紧字距，与 Geist/Inter 语气一致。

## 2. 文件

| 文件 | 说明 |
|---|---|
| `leaseguard-logo-primary.png` | 主锁定组合（生成原图，1254×1254，白底） |
| `leaseguard-logo-primary-trimmed.png` | 主组合裁边版，用于排版与预览 |
| `leaseguard-mark.png` | 图形标（透明背景，1254×1254） |
| `mark-black-256.png` / `mark-white-256.png` | 正形 / 反白小尺寸素材 |
| `leaseguard-app-icon-1024.png` / `-512.png` / `-128.png` | App icon（ink 圆角方底 + 反白图形） |
| `logo-preview.png` | 使用预览表（1600×1000 @2x） |
| `preview.html` | 预览表源文件（可改后重新渲染） |
| `../concepts/concept-01-filled.png` | 备选 1：实心盾（已选此方向做主稿） |
| `../concepts/concept-02-outline.png` | 备选 2：描边盾（更轻，小尺寸弱于实心版） |

## 3. 使用规则（概念级）

- **锁定组合**：横向主组合用于文档页眉、README、PPT 封面；图形标单独用于头像、favicon、App icon。
- **最小尺寸**：图形 16px（正形）/ 24px（反白）；主组合最小宽度 120px。
- **安全边距**：四周 ≥ 图形宽度的 12.5%；icon 内图形不超过画布 60%。
- **颜色**：只用 ink `#0A0A0A` / paper `#FFFFFF`；深色底用反白，不引入第二种品牌色。
- **禁止**：渐变、投影、描边描边、旋转、拉伸、给勾形换色、在图形内加文字、把 ember 红用于 logo。

## 4. 生成与复现

- 生图模型：`gpt-image-2.5-flare`；主组合 prompt 关键词：flat vector monochrome logo, folded document page forming shield, negative-space check, solid #0A0A0A on #FFFFFF, exact wordmark "租安 LeaseGuard", no gradients/shadows.
- 图形标由主组合经 image edit 去掉文字与背景生成；icon 与反白素材由 Python/PIL 合成（`leaseguard-app-icon-*.png`）。
- 预览表由 `preview.html` 经 Chrome headless 以 1600×1000 @2x 导出。

## 5. 下一步（正式使用前）

1. **矢量重绘**：按几何网格重绘 SVG（盾宽:高 ≈ 0.86:1，圆角与折角角度固定），确保 16px 清晰；
2. **字标**：用 Geist/Inter 加粗字重重新排「租安 LeaseGuard」，中文用思源黑体/苹方 600；
3. **可选**：做一版微调（勾形端点切平、折角三角比例、icon 内负空间加大），再评审锁定。
