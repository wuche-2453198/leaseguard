# UI 原型说明 UI Mockups

> 历史说明（2026-11-16）：本目录的 `html/01–07` 与 `png/01–07` 是 2026-10 的上一轮原型，仍可作为历史源文件，但**不再用于 SRS 第 8 章**。当前界面为 Design 阶段定稿的 LeaseLine 十屏原型，正文截图在 `png/leaseline/`，源文件在 `DESIGN/ui/leaseline/index.html`。

本目录保存 2026-10 的 7 屏高保真原型，均为本地 HTML/CSS（无外部 CDN、字体或图片依赖），可离线打开与复现。当前 SRS 第 8 章与独立建模文件已改用 LeaseLine 定稿界面，见 `png/leaseline/`。

## 1. 屏幕清单

| 屏 | 文件 | 主阶段 | 主用例 | 导出图 |
|---|---|---|---|---|
| 01 | `html/01-upload.html` | 合同审查 | UC-02 | `png/01-upload.png` |
| 02 | `html/02-risk-list.html` | 合同审查 | UC-03、UC-04 | `png/02-risk-list.png` |
| 03 | `html/03-risk-card.html` | 合同审查 | UC-03–UC-05 | `png/03-risk-card.png` |
| 04 | `html/04-evidence.html` | 入住存证 | UC-06、UC-07 | `png/04-evidence.png` |
| 05 | `html/05-deposit.html` | 退租核算 | UC-08/UC-09 | `png/05-deposit.png` |
| 06 | `html/06-dispute.html` | 争议材料 | UC-10–UC-12 | `png/06-dispute.png` |
| 07 | `html/07-autonomy.html` | 全局设置 | UC-11、UC-13、UC-14 | `png/07-autonomy.png` |

## 2. 设计系统

见 `DESIGN.md`（V2）：锁定用户提供的 shadcn/ui 风格参考，统一样式在 `mockup.css`。画布 `#F5F5F5`、纸面 `#FFFFFF`、侧栏 `#FAFAFA`、墨色 `#0A0A0A`、灰字 `#737373`、细线 `#E5E5E5`；破坏色 `#E7000B` 仅用于删除与禁用。按钮/输入/徽章 18px 胶囊圆角，卡片 24px 圆角；Geist/Inter 字阶（12–48px）。侧栏品牌位使用 `assets/leaseguard-app-icon-128.png`（Page Shield 概念标，来源 `brand/logo/`）。

## 3. 复现

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless=new --disable-gpu --no-sandbox --hide-scrollbars \
  --force-device-scale-factor=2 --window-size=1600,1000 \
  --user-data-dir="$PWD/.tmp/chrome-mock" \
  --screenshot="$PWD/SRS/mockups/png/01-upload.png" \
  "file://$PWD/SRS/mockups/html/01-upload.html"
```

7 屏统一 1600×1000 视口、@2x 输出（3200×2000）；选入 SRS 的截图按 16cm 宽插入，建议在 PDF 中放大查看细节。

## 4. 说明

- 原型中的合同、押金、日期、手机号、证件号均为合成数据或脱敏展示；不包含任何真实个人信息。
- 侧栏品牌位统一使用 Page Shield 概念标 `assets/leaseguard-app-icon-128.png`，不再使用文字占位方块。
- 规则库版本 `v0.9` 与案件日期为演示设定，不代表发布计划。
- 每屏底部固定免责声明，导出须确认当前内容，发送和提交由租客在系统外自行完成。
- 07 屏人工交接按 SRS v2.0 统一口径：四类阈值任一命中或租客主动要求时，由系统**自动创建**交接任务（A2，内部可逆、接单前可撤回）；法律顾问人工处理，租客决定采纳；导出须确认，发送和提交由租客自行完成；确认不能开启代发、代提交等 A3 禁止动作。
