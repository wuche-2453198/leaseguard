# UI 设计 · LeaseLine（全量闭环）

> 2026-11-12 · 已选定 **B 租途线路** 为主方向，借 C 证据链追溯；A/C 与上一轮方案已删除，只保留 B。
> 入口：[`index.html`](index.html) · 决策与视觉规格：[`PROPOSALS.md`](PROPOSALS.md) · 屏览板：[`board/compare.png`](board/compare.png)

## 打开

浏览器打开 [`leaseline/index.html`](leaseline/index.html)。四线条导航真实跳转四段闭环；「更多屏幕」达 07/08/09/10；「演示」切换六态。

深链：`?view=upload|list|card|evidence|reconcile|dispute|autonomy|failed|handoff|consultant`；移动截图加 `&frame=390`。

## 结构

- `leaseline/` 选定方向全量 10 屏可交互原型 + `png/`（10 桌面 + 5 移动）。
- `_shared/case-data.md` 内容底座（事实不改）。
- `board/` 屏览板。

## 已验证

桌面 1440 / 移动 390 无横向滚动、无控制台错误；闭环（审查→存证→核算→争议→交接）与 A1 闸机、校验阻断、出域台账、顾问线框均实测。

2026-11-13 复核：彩色小标签改用深一档文字色后，6 个主屏正文与标签 0 项低于 4.5:1（禁用控件按 WCAG 豁免）；A1 面板改为带名称的 region，打开后焦点到标题、勾选后焦点保留、Esc 关闭并回到触发按钮；移动端「已入函」改为「移出修订函」、置信度移入卡片、争议包导出补前置禁用、可点控件补足 44 px。15 张样张与屏览板已按修订重出。

## 复现 PNG

```bash
bash tools/render_html.sh DESIGN/ui/leaseline/index.html out.png 1440 1000 2
```
2026-11-13 关键流程修订：确认绑定当前内容与去向；新增主张/证据、切换通道或修订函条目变化时清除旧确认，执行前再核对，取消及重复执行有守卫。13项交互回归和十屏×1440/375/320共30个布局组合通过；本记录不替代全量WCAG或生产服务验证。
