# 9 参考文献 References

本章列出直接支撑需求方法的资料。两部法规是规则库的依据；两本教材提供需求分析、用例建模与非功能需求的写法；两篇论文分别支撑 agent 自主边界与机器学习需求。每条英文注释说明文献内容以及本项目如何使用它，长度控制在 30 至 60 个英文词，符合作业要求。

**R1. 国务院. 住房租赁条例（国务院令第 812 号）[Z]. 2025-07-16 公布，2025-09-15 施行.**

https://www.mee.gov.cn/zcwj/gwywj/202507/t20250722_1123995.shtml

注释：This regulation is the legal foundation of the rule library. Article 10 requires a lease to specify the deposit amount, return time and deduction conditions. We use these elements to check contracts and flag missing terms, without inventing a statutory deadline. It also names dispute channels for our material templates.

**R2. 全国人民代表大会. 中华人民共和国民法典[Z]. 2020-05-28 通过，2021-01-01 施行.**

https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_60fb3863b7364b759123a42d1df568ca.html

注释：The Civil Code supplies the contract and lease framework that the rule library relies on for deposits, maintenance, normal wear and subletting. We cite it when the regulation is silent, and we separate provisions that are clearly mandatory from those that may be adjusted. The product presents references, not legal determinations.

**R3. Kendall, K. E., & Kendall, J. E. Systems Analysis and Design (10th ed.)[M]. Harlow: Pearson, 2019.**

注释：A standard textbook on systems analysis and design. It organizes the requirements discovery, use-case modelling and interface evaluation methods used in Chapters 2, 5 and 8. Its feasibility framework, covering technical, economic, organizational and legal concerns, shaped how we judged the four-stage MVP.

**R4. Sommerville, I. Software Engineering (10th ed.)[M]. Boston: Pearson, 2016.**

注释：A software engineering textbook that separates functional from non-functional requirements and insists that requirements be verifiable. We used its treatment of evolutionary delivery and risk management to write the roadmap and the supplementary specification, and its quality-attribute vocabulary to make each target measurable.

**R5. Arora, C., Vogelsang, A., & Sharma, A. Specifying the Delegated-Autonomy Boundary: Requirements Engineering for Agentic AI[EB/OL]. arXiv:2607.17225, 2026.**

https://arxiv.org/abs/2607.17225

注释：This paper treats delegated authority and human oversight as explicit requirements for agentic systems. It proposes an Agency Justification Record and an Agentic Delegation Policy. We adapted its boundary perspective into four autonomy levels, a tool whitelist and handoff thresholds; the labels A0 to A3 are our project's, not a course template.

**R6. Alves, A. P. S., Kalinowski, M., Giray, G., et al. Status Quo and Problems of Requirements Engineering for Machine Learning: Results from an International Survey[EB/OL]. arXiv:2310.06726, 2023.**

https://arxiv.org/abs/2310.06726

注释：An international survey of how practitioners specify machine learning systems and where requirements work breaks down. Its findings on data quality, model reliability and explainability led us to require versioned evaluation data, explicit acceptance metrics and a failure-case library. The survey motivates those categories; it does not validate our numerical thresholds.
