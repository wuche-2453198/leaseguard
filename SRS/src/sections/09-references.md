# 9 参考文献 References

> 说明：按 GB/T 7714 风格著录；每条附 30–60 words（中文约 60–120 字）注释，说明文献内容与本项目如何使用。网络资源访问日期均为 2026-10-29。市场数据为二手转引，已在正文标注。

## 9.1 法规与标准 Legal Instruments and Standards

**R1. 国务院. 住房租赁条例（国令第 812 号）[Z]. 2025-07-21 公布，2025-09-15 施行.** 中国政府网，https://www.gov.cn/zhengce/content/202507/content_7032955.htm（访问日期 2026-10-29）。

注释：首部住房租赁行政法规，规定实名备案、押金数额与返还时间及扣减情形、维修腾退、经纪机构责任与纠纷路径。本项目以其为规则库底座，把第十条押金要素、第三十五条纠纷路径、第八条实名备案等映射为审查规则与风险卡依据。

**R2. 全国人民代表大会. 中华人民共和国民法典[Z]. 2020-05-28 通过，2021-01-01 施行.** 国家法律法规数据库，https://flk.npc.gov.cn（访问日期 2026-10-29）。

注释：合同编为条例未覆盖的问题提供上位法依据。本项目引用第五百八十六条定金上限、第七百一十条自然损耗、第七百一十二/七百一十三条维修义务、第七百一十六条转租与格式条款规则，用于区分「明确禁止」与「可能无效或可调整」两类风险。

## 9.2 领域书籍 Books

**R3. Kendall, K. E., & Kendall, J. E. Systems Analysis and Design (10th ed.)[M]. Harlow: Pearson, 2019.**

注释：系统分析与设计经典教材，覆盖 SDLC、需求获取、用例建模、界面设计与可行性分析。本项目以其需求漏斗与参与式设计方法组织第 2、5、8 章，并用其技术/经济/组织/法律可行性框架检查四段 MVP 的落地条件。

**R4. Sommerville, I. Software Engineering (10th ed.)[M]. Boston: Pearson, 2016.**

注释：软件工程标准教材，区分功能与非功能需求，强调需求应可验证。本项目参考其非功能需求分类与演进式交付、风险管理章节撰写第 4、7 章，使每条需求都有指标、测量方法与验收时点。

## 9.3 论文与行业报告 Articles and Industry Reports

**R5. Arora, C., Vogelsang, A., & Sharma, A. Specifying the Delegated-Autonomy Boundary: Requirements Engineering for Agentic AI[EB/OL]. arXiv:2607.17225, 2026.** https://arxiv.org/abs/2607.17225（访问日期 2026-10-29）。

注释：提出「委托—自主边界」的需求工程框架，主张在 SRS 之外配套授权理由记录与委托策略。本项目据此设计 A0–A3 自主等级、13 条授权记录与人工交接阈值，回应 agentic 系统「能力越强、边界越要写清」的评审关切。

**R6. Alves, A. P. S., Kalinowski, M., Giray, G., et al. Status Quo and Problems of Requirements Engineering for Machine Learning: Results from an International Survey[EB/OL]. arXiv:2310.06726, 2023.** https://arxiv.org/abs/2310.06726（访问日期 2026-10-29）。

注释：基于 25 个国家 188 份问卷，总结 ML 系统需求工程的常见问题：数据质量难约定、验收标准模糊、模型行为难规格化。本项目据此把评测集构成、recall/precision 阈值、置信度与人工复核写入第 7.3 节，避免用演示代替验收。
