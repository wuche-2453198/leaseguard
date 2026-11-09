# 图源与 PNG 资产索引

> 已渲染好的 PNG 在 `png/`，可直接插入 PPT；源文件在 `./*.mmd`（Mermaid）与 `svg/`（中间产物）。
> 风格：单色、纸白底、无阴影、中文正常、已裁白边。

## 1. 可用 PNG（直接插入）

| PNG | 用于 | 尺寸（px） | 说明 |
|---|---|---|---|
| `png/c4-l2.png` | S3 架构全景 | 2400×914 | 9 节点容器图；Egress Gateway 黑色实心强调 |
| `png/harness.png` | S4 备用 | 2400×204 | 极宽条状 → **建议 S4 用原生形状重绘** |
| `png/rule-llm.png` | S5 备用 | 2400×672 | 三段式；**建议原生重绘**（3 个大框即可） |
| `png/egress-dfd.png` | S6 备用 | 2400×349 | 出域 DFD；**建议原生重绘**（线性 5 节点 + 阻断支路） |
| `png/seq-uc02.png` | S7 用例实现 | 2221×1261 | 8 生命线 / 11 消息；贴图时缩到版心宽 ≤1600px |
| `png/case-model.png` | 附录/Q&A 备用 | 2400×1160 | 类图；**不放在 S8 正文**（半屏会太小） |
| `png/handoff-state.png` | S8 状态机 | 2400×311 | 横向状态机；全宽插入 |

> 简单线性图（S4/S5/S6）请优先用 PPT 原生形状重绘：`SLIDE-CONTENT.md` 每页已给节点/连线规格，字号与间距更可控。

## 2. Mermaid 源（改图用）

| 文件 | 图 |
|---|---|
| `c4-l2.mmd` | C4 L2 容器图（9 节点精简版） |
| `harness.mmd` | Agent = 模型 + Harness |
| `rule-llm.mmd` | 规则裁决三段式 |
| `egress-dfd.mmd` | 出域数据流（唯一收口 + 反向白名单 + 阻断） |
| `seq-uc02.mmd` | 一次合同审查（UC-02/03）用例实现 |
| `case-model.mmd` | Case 聚合根类图（附录用） |
| `handoff-state.mmd` | HandoverTask 状态机 |

## 3. 重新渲染（如需改图）

```bash
# 任选其一
npx -y @mermaid-js/mermaid-cli -i c4-l2.mmd -o png/c4-l2.png -b white --size 2400 -p puppeteer.json
# 或在线：https://mermaid.live 导出 PNG（≥2x）
```

- 中文渲染依赖本机字体（PingFang SC）；若出现方框，改用本机或在线渲染。
- 视觉规则见 `../PPT-SPEC.md` §3.1：单色、1.5px 线、无阴影、图内标签 ≥14pt。
- `mmdc.css` 用于压掉默认阴影；`puppeteer.json` 指向本机 Chrome（提交时不必带，说明即可）。

## 4. 注意

- 这些 PNG 是**演示用简化图**；正式设计文档中的 C4/UML 图以 `DESIGN/models/` 为准（后续制作）。
- 图中数字/措辞若与 `../FACTS-QA.md` 冲突，以 FACTS-QA 为准。
