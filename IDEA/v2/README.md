# IDEA v2 · 变更说明与重建指南

> 交付物：**`IDEA/v2/idea-brief-v2.pdf`**（4 页 A4，595.5 × 842.25 pt）
> 版本：**v2 · 2026-10-22 · 四页**（2026-10-22 晚 R1：法律口径保守化 + 重导出）
> 基线：v1 · 2026-10-12 · 三页（`IDEA/idea-brief.md`、`IDEA/idea-brief.pdf`、`IDEA/page1–3.svg`，**未改动**）
> 变更目的：按课程 AI Tools Policy 要求，在原有 3 页基础上新增 1 页独立的「AI 工具使用情况 AI Tools Usage」，形成 4 页 A4 交付稿。
> 提交版本：**`IDEA/v2/idea-brief-v2.pdf`（主版本，rsvg 管线，矢量 + 文本层可检索）**；Chrome 打印产物仅作 fallback，存放于 `IDEA/v2/backup/`，**不用于提交**。
> 法律口径一致性：**第 1–3 页为 v1 原貌修订版；法律口径以 SRS v2.0 正文的保守表述为准（2026-10-29 起附录 C–H 与 BR 编号已归档，不再引用）。**

---

## 1. 变更清单（v1 → v2）

| # | 变更 | 位置 | 说明 |
|---|---|---|---|
| 1 | **新增第 4 页**：AI 工具使用情况（AI Tools Usage） | `IDEA/v2/page4.svg` | 独立 A4 页；按 AI Tools Policy 六行披露：工具链 / 成本 / 优缺点 / 验证 / 增强 / 工件 |
| 2 | 页码 `1/3→1/4`、`2/3→2/4`、`3/3→3/4` | `IDEA/v2/page1–3.svg` | 仅改页脚页码数字，版式不动 |
| 3 | 第 1 页页脚加「AI 工具使用情况见第 4 页」 | `IDEA/v2/page1.svg` | 与「数据来源见第 3 页页脚」同行并列 |
| 4 | 三页加版本标记「IDEA v2 · 2026-10-22」 | `IDEA/v2/page1–3.svg` 页头右上角 | 8.6px 灰色，不挤占原有内容 |
| 5 | 文字源稿 v2 | `IDEA/v2/idea-brief-v2.md` | 版本行改为 v2·四页；原 1–9 节不变；末尾新增第 10 节「AI 工具使用情况」 |
| 6 | AI 提示词范式（披露用） | `IDEA/ai-artifacts/prompts-idea.md` | 重建的提示词模板 3–5 条 + 用途/限制/追溯说明 |
| 7 | 4 页组装（Chrome 打印路径） | `IDEA/v2/assemble.html` | 4 个 SVG 按 A4 页面顺序嵌入，`@page{size:A4;margin:0}`；供备选打印路线使用 |
| 8 | **印刷成品（主）** | `IDEA/v2/idea-brief-v2.pdf` | 4 页 A4（595.5×842.25 pt）、矢量文字、文本层可检索；与 v1 同一渲染管线 |
| 9 | 印刷成品（备选，Chrome，**不提交**） | `IDEA/v2/backup/idea-brief-v2-chrome-fallback.pdf` | 按任务书 Chrome 命令输出（594.96×841.92 pt）；视觉一致，但文本层为 Type 3 码位映射、检索不可靠，故仅留档 |
| 10 | 逐页预览 | `IDEA/v2/preview/p-1…4.png` | 由主 PDF 用 `pdftoppm -png -r 100` 渲染，便于快速查看 |
| 11 | **R1** 第 3 页法律口径保守化 | `IDEA/v2/page3.svg`「关键业务规则」 | 3 句改为保守口径（订金、口头承诺、虚假房源）；列宽 40–392 复核无溢出 |
| 12 | **R1** 市场定位措辞 | `IDEA/v2/idea-brief-v2.md` §4 | 「是唯一落在该象限的产品」→「我们尚未发现同类工具」；该句只在文字源稿，PDF 页面无此句 |
| 13 | **R1** v2 说明小字 | `IDEA/v2/page4.svg` 页脚上方 | 7.4px 灰字：「v2 说明：第 1–3 页为 v1 原貌修订版；法律口径以 SRS v2.0 正文的保守表述为准。」 |
| 14 | **R1** 重新导出 + 截图存证 | `IDEA/v2/idea-brief-v2.pdf`、`IDEA/v2/preview/changes/*` | 4 页 A4 重导出（mtime 2026-10-22 15:45:49）；3 处法律句 + v2 说明 300 dpi 截图 |

**前三页最小修改核查**（与 `IDEA/page1–3.svg` 逐行 diff，仅以下行有变化）：

- `page1.svg`：新增 1 行版本标记；页脚 2 行（提示句 + 页码）。
- `page2.svg`：新增 1 行版本标记；页脚页码 1 行。
- `page3.svg`：新增 1 行版本标记；页脚页码 1 行；R1 修改「关键业务规则」3 行（订金 / 口头承诺 / 虚假房源）。
- 其余正文、图形、配色、坐标一律未动；100 dpi 像素比对差异只集中在版本标记与页脚（其余为字形抗锯齿的子像素差异）。

---

## 2. 文件清单

| 文件 | 类型 | 说明 |
|---|---|---|
| `IDEA/v2/idea-brief-v2.pdf` | **成品（主）** | 4 页 A4（595.5×842.25 pt），矢量文字，文本层可检索，提交用 |
| `IDEA/v2/backup/idea-brief-v2-chrome-fallback.pdf` | 成品（备选，**不提交**） | Chrome headless 打印版本（594.96×841.92 pt），视觉与主版本一致，留档对照 |
| `IDEA/v2/page1.svg` | 源 | 第 1 页（主视觉）· 页码 1/4、版本标记、AI 页提示 |
| `IDEA/v2/page2.svg` | 源 | 第 2 页（方案与市场定位）· 页码 2/4、版本标记 |
| `IDEA/v2/page3.svg` | 源 | 第 3 页（架构与实施）· 页码 3/4、版本标记、R1 法律口径保守化（3 行） |
| `IDEA/v2/page4.svg` | 源 | **新增**第 4 页「AI 工具使用情况 AI Tools Usage」 |
| `IDEA/v2/assemble.html` | 组装 | 4 页 A4 打印容器（每页 210mm×297mm，overflow:hidden），Chrome 备选路线 |
| `IDEA/v2/idea-brief-v2.md` | 文字源稿 | v2 文字版（新增第 10 节，与 page4 对应） |
| `IDEA/ai-artifacts/prompts-idea.md` | 披露 | 重建的提示词范式（报告可视化 / 图表生成 / 版式调整） |
| `IDEA/v2/preview/p-1…4.png` | 预览 | 主 PDF 的 100 dpi 逐页渲染，人工校对用 |
| `IDEA/v2/preview/changes/*.png` | 截图存证 | R1 改动 300 dpi 截图：`p3-rule-br12`、`p3-rule-br16`、`p3-rule-br19`、`p3-rules-block`、`p4-v2-note` |
| `IDEA/idea-brief.md` / `.pdf` / `page1–3.svg` / `page1–3.png` | 基线 | **v1 原件，未改动**（保留作对照） |

---

## 3. 版式规范（与前三页一致）

- 画布：794×1123 SVG 用户单位 = 210×297mm（A4 纵向）；页边距左右 40、内容宽 714。
- 字体：`Source Han Sans CN`，回退 `Hiragino Sans GB`、`sans-serif`（与 page1 的 style 定义一致）。
- 字距 / 渲染（第 4 页）：`letter-spacing:0`、`text-rendering:geometricPrecision`，全部 text 共用同一字体栈与字号体系；表格列宽 88 / 166 / 286 / 174（总 714）。
- 字号层级：页面标题 16px；区块标题 11px；小标题 10px；正文 9 / 8.6 / 8.2px；脚注 7.8px；数字强调 20–27px。
- 色板：白底；主文字 `#111827`、正文 `#374151`、次要 `#6B7280`；主色 `#1D4ED8` + 浅底 `#DBEAFE`；绿 `#065F46` + `#ECFDF5`；琥珀 `#B45309` + `#FEF3C7`；分隔线 `#E5E7EB`；风险红仅 `#B91C1C`（第 4 页未使用）。
- 第 4 页结构：页头（标题 + 版本 + 元信息）→ 披露范围提示框 → ① 工具链表 → ② 成本 / ③ 优缺点双卡 → ④ 验证 / ⑤ 增强双卡 → ⑥ 工件卡 → 页脚（`AI 工具使用情况 · 租安 LeaseGuard · 2026-10-22` + `4 / 4`）。

---

## 4. 渲染 / 重建命令

在仓库根目录（`system analysis and design/`）执行，保证 `$PWD` 正确。

### 4.1 主路线：SVG → PDF（与 v1 同管线，推荐）

```bash
# 1) 逐页 SVG → 单页 PDF（输出 A4：595.5×842.25pt，字体以 CID Type 0C 子集嵌入）
rsvg-convert -f pdf -o /tmp/p1.pdf IDEA/v2/page1.svg
rsvg-convert -f pdf -o /tmp/p2.pdf IDEA/v2/page2.svg
rsvg-convert -f pdf -o /tmp/p3.pdf IDEA/v2/page3.svg
rsvg-convert -f pdf -o /tmp/p4.pdf IDEA/v2/page4.svg

# 2) 合并为 4 页（顺序 1→4）
pdfunite /tmp/p1.pdf /tmp/p2.pdf /tmp/p3.pdf /tmp/p4.pdf IDEA/v2/idea-brief-v2.pdf

# 3) 校验页数 / 尺寸（期望：Pages 4；Page size 595.5 × 842.25 pts）
pdfinfo IDEA/v2/idea-brief-v2.pdf | grep -E "Pages|Page size"

# 4) 校验矢量文字：无栅格图；文本层可直接检索
pdffonts IDEA/v2/idea-brief-v2.pdf | head
python3 -c "import re;d=open('IDEA/v2/idea-brief-v2.pdf','rb').read();print('raster images:',len(re.findall(rb'/Subtype\\s*/Image',d)))"
pdftotext -f 4 -l 4 IDEA/v2/idea-brief-v2.pdf - | grep -E "工具使用情况|12–16 人时"

# 5) 逐页渲染预览（100 dpi）
pdftoppm -png -r 100 IDEA/v2/idea-brief-v2.pdf IDEA/v2/preview/p
```

> 工具：`rsvg-convert 2.62.3`（cairo 1.18.4 / pango 1.57.1）+ poppler `pdfunite`；v1 三页也由同一管线产出，因此字体嵌入方式、页面尺寸与文本层行为完全一致。

### 4.2 备选路线：Chrome 打印（保留任务书命令）

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless=new --disable-gpu --no-sandbox \
  --user-data-dir="$PWD/.tmp/chrome-idea" \
  --print-to-pdf="$PWD/IDEA/v2/backup/idea-brief-v2-chrome-fallback.pdf" \
  --no-pdf-header-footer --print-to-pdf-no-header \
  "file://$PWD/IDEA/v2/assemble.html"

pdfinfo IDEA/v2/backup/idea-brief-v2-chrome-fallback.pdf | grep -E "Pages|Page size"
pdftoppm -png -r 100 IDEA/v2/backup/idea-brief-v2-chrome-fallback.pdf /tmp/v2chrome
```

> 说明：Chrome 路线输出 594.96×841.92 pt，视觉与主版本一致；但其对 CJK 字体生成 Type 3 字形映射，`pdftotext` 会把部分汉字映射成部首/兼容码位（如「工」→「⼯」），故以 rsvg 路线作为提交主版本。
> **若遇到字体缺失或 SVG 外链不生效**：把 4 个 SVG 的 `<svg …>` 直接内联到 `assemble.html` 的 `.page` 容器（去掉 `img`），仍按 A4 打印。

---

## 5. 质量检查记录（v2 自检）

| 检查项 | 结果 |
|---|---|
| PDF 页数 / 尺寸 | 4 页；**595.5 × 842.25 pt（A4，与 v1 完全一致）** |
| 文字是否为矢量 | 是。字体为 CID Type 0C 子集 + Type 3 矢量字形（与 v1 同类）；PDF 内 `/Subtype /Image` 数为 **0**；无截图拼贴 |
| 文本层 | `pdftotext` 可直接提取并检索（“AI 工具使用情况”“≈ 12–16 人时”均命中）；R1 后命中「按约定与交易习惯处理」「证据线索」「涉嫌违反条例」，旧表述 0 残留 |
| 页码 | 逐页 `pdftotext` 校验：`1/4`、`2/4`、`3/4`、`4/4` |
| 逐页视觉检查 | 4 页逐页渲染检查：文字正常、无重叠/溢出/裁切；第 4 页与前三页同字体、同色板、同标题层级；表格列宽已放开、逐行文字度量复核无溢出 |
| 与 v1 一致性 | 第 1–2 页与 v1 像素比对差异仅在版本标记/页码（其余为字形抗锯齿）；第 3 页另含 R1 法律表述 3 行 |
| R1 修订核验 | 3 处新表述右边界 355–366 < 列界 392，无溢出/重叠；v2 说明右边界 340；页码 1/4–4/4；4 页 A4 矢量 |
| 方案边界 | 第 4 页只记录 idea 阶段 AI 使用；未新增数据、法条、团队名；未知项均标 `[待核实]` |
| 原文件保护 | `IDEA/idea-brief.*`、`IDEA/page1–3.svg` 未覆盖；所有新内容在 `IDEA/v2/` 与 `IDEA/ai-artifacts/` |

---

## 6. `[待核实]` 清单（提交前需用户替换）

| # | 位置 | 内容 | 说明 |
|---|---|---|---|
| 1 | `page4.svg` 成本卡 / 第 10.2 节 | token 消耗「未单独统计 `[待核实]`」 | Qoder 内调用未导出用量；如有记录可替换为实际 token 数 |
| 2 | `page4.svg` 成本卡 / 第 10.2 节 | 人工工时「≈ 12–16 人时 `[待核实]`」 | 团队 3 人合计；与 SRS 第 11.2 节数值一致（12–16 人时），按实际投入替换 |
| 3 | `page4.svg` 成本卡 / 第 10.2 节 | 「其中：可视化制作 ≈ 4–6 人时 `[待核实]`」 | 12–16 人时区间内的子项估计 |
| 4 | `page4.svg` 成本卡 / 第 10.2 节 | 「如后续超出免费额度，费用另计 `[待核实]`」 | 是否超出免费额度需按 Qoder 账户确认 |
| 5 | 全部页面页头 / `page4.svg` 元信息行 | 团队名已统一为「**租安 LeaseGuard 团队**」 | 2026-10-29 修复并重出 4 页 PDF；如团队正式名称不同，替换 4 页 SVG 后重出 |

> 说明：`[待核实]` 只出现在成本 / 工时等非关键处；评分核心内容（问题、方案、架构、数据）不含未核实数字。

---

## 7. 已知限制与决策

1. **两条打印管线的取舍**：提交固定用主版本 rsvg-convert（与 v1 一致：595.5×842.25 pt、CID 字体、干净文本层）；Chrome 版本（594.96×841.92 pt、Type 3 码位映射、文本层含部首码位）已移至 `IDEA/v2/backup/idea-brief-v2-chrome-fallback.pdf` 留档，**不用于提交**，以免误选。
2. **字体**：使用系统已安装的 Source Han Sans CN；若换机器缺字体，会回退 Hiragino Sans GB（视觉近似）。SVG 内嵌 style 已声明回退链。
3. **AI 披露范围**：第 4 页按已确认事实，只记录 **idea 阶段**的 Qwen3.8-Flash（Qoder 调用）用于可视化制作；SRS 阶段的 AI 使用按总纲在 SRS 第 11 章披露，不在本页重复。
4. **团队名**：已统一为「租安 LeaseGuard 团队」（2026-10-29），4 页 SVG、文字源稿与 PDF 同步更新。
5. **不新增事实**：第 4 页引用的 6 个需求数字均来自 v1 第 3 页页脚所列二手来源；未新增任何统计数字。
