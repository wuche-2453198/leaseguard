# Part II 机检报告（check_design.py）

> 自动生成，请勿手改。复现：`python3 tools/check_design.py --report DESIGN/review/check-report.md`

| 项 | 值 |
|---|---|
| 结论 | **WARN** |
| PASS / WARN / FAIL | 30 / 3 / 0 |
| 扫描章节 | 11 个 |
| 数据来源 | `DESIGN/src/sections/`（不改正文） |

## 逐条结果

| 状态 | 检查项 | 说明 |
|---|---|---|
| PASS | 九项交付物齐全 | 9/9 项均有对应章节（1、2、3、4、5、6、7、8、9） |
| PASS | 章节文件齐全 | 11 个章节文件均在位 |
| PASS | H1 章号与文件号一致 | 11 个章节标题编号正确 |
| PASS | ADR 条数与编号连续 | 14 条（ADR-01…ADR-14） |
| PASS | ADR 必填字段完整 | 14 条均含 Status/Context/Options(≥2)/Decision/Consequences/Related |
| WARN | ADR 六问自检 | 0/14 条含六问自检 |
| PASS | CHG 条数 | 13 条（表 4-1 与逐条说明一致） |
| PASS | CHG 条数与编号连续 | 13 条（CHG-01…CHG-13） |
| PASS | CHG 四要素 | 13 条均含 改什么/为什么/影响/追溯 |
| PASS | OI 条数 | 15 条（总览表与逐条说明一致） |
| PASS | OI 条数与编号连续 | 15 条（OI-01…OI-15） |
| PASS | OI 验证方法与成功判据 | 15 条均含 问题/为何不确定/验证方法/成功判据/决策期限 |
| PASS | QAS 条数与编号连续 | 10 条（QAS-01…QAS-10） |
| PASS | QAS 含可度量目标 | 10 条均含数值/≤/≥ 度量与架构战术 |
| PASS | REF 条数与编号连续 | 10 条（REF-01…REF-10） |
| PASS | REF 字数 200–300 且含 Influence on design | 10 条均达标（REF-01=217 REF-02=216 REF-03=219 REF-04=222 REF-05=219 REF-06=249 REF-07=228 REF-08=257 REF-09=240 REF-10=247） |
| PASS | 设计图 PNG 存在 | 17/17 张 PNG 均命中唯一设计 ID |
| PASS | 图号连续 | C4-01…04 / CLS-01…04 / SEQ-01…04 / STM-01…03 连续，单张 EGR-01、DEP-01 |
| WARN | 正文图片引用数 | Markdown 图片引用 12 处（期望 17） |
| PASS | 图片题注与路径规范 | 17 处题注均以设计图号开头，路径均在 models/png/ 下 |
| WARN | 图号正文引用 | 4 张图仅出现在题注、正文未引用：CLS-03、SEQ-03、SEQ-04、STM-01 |
| PASS | 图配文 150–250 字 | 17 张图的叙述字数均在 100–420 字粗检区间内 |
| PASS | 表号按章连续 | 32 个编号表，无跳号（表 1-1…1-8、表 2-1…2-1、表 3-1…3-6、表 4-1…4-1、表 5-1…5-6、表 6-1…6-3、表 8-1…8-5、表 9-1…9-2） |
| PASS | 表号引用命中 | 正文引用的本仓表号均存在 |
| PASS | 数字白名单 | 全部度量类数字均在登记表内（45 条白名单） |
| PASS | 试点期降级口径 | 9 处 99.5%/15 min 均带试点或降级语境 |
| PASS | A0–A3 与人工交接口径 | A0–A3 定义、A3 永久禁用、自动创建/可撤回/48 h、四类阈值齐全 |
| PASS | A3 无执行路径 | 未发现 A3 可开启/可执行的表述 |
| PASS | 新增需求编号登记 7 个 | FR-AG-09/10、FR-AC-07/08、FR-EV-07、NFR-M-04/05 均出现 |
| PASS | 8 个白名单工具 | 8 个工具名全部出现：ocr_extract、clause_extract、rule_match、evidence_hash、deposit_calc、doc_generate、notice_send、human_handoff |
| PASS | 禁用词 | 无 TODO/TBD/FIXME/待定/待补/待写/大概/v1.1/附录 C–H/BR-xx |
| PASS | 待核实标记 | 无「待核实」残留 |
| PASS | SRS 图表引用带前缀 | 6 处 SRS 图/表引用均带前缀，无裸引用 |

## 需处理项

- **[WARN] ADR 六问自检**：0/14 条含六问自检
- **[WARN] 正文图片引用数**：Markdown 图片引用 12 处（期望 17）
- **[WARN] 图号正文引用**：4 张图仅出现在题注、正文未引用：CLS-03、SEQ-03、SEQ-04、STM-01
  - 提示：canon §7.4：每张图应有 150–250 字叙述并说明回答什么问题
