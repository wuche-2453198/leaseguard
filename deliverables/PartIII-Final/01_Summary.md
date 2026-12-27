# 01  项目摘要

## 一笔清洁费如何核对

租客交了 3,500 元押金，退租时收到一笔 800 元的墙面清洁费。合同里是否允许扣除自然损耗？入住时墙面的照片能说明什么？如果租客拿不出发票，还能否把双方说法整理出来？租安 LeaseGuard 把这些问题放在同一宗案件中，保留条款原文、照片、扣款主张和租客确认过的版本，方便双方沿着同一组材料核对。

在合成案例中，租客先检查维修责任、自然损耗和提前解约三处提示，随后按房间归档照片。核算时，租客把客厅照片和第四条关联到清洁费。若扣款全额成立，返还额为 2,700 元。若这笔扣款完全不成立，则返还 3,500 元。系统展示两端之间的参考区间，让租客看见分歧来自哪一项。租客确认后，可以按人民调解通道整理带水印的材料。顾问只能就授权任务提供意见，采纳权留给租客。

## 从设计假设到原型

Part II 设想用本地文字识别、模型抽取、版本化规则和模型解释处理合同，并把耗时工作交给独立进程。Part III 保留了异步处理，将队列落实到数据库任务表。默认路径用本地规则完成初筛。租客可以预览筛选后的条文，自行决定是否调用模型。服务端把摘录与原文逐字核对，不能定位的建议无法直接进入结果。这样即使外部服务暂时不可用，租客仍可继续核查。

双押金实验暴露了一个风险。程序能从正文读出金额，却无法仅凭出现顺序判断补充协议是否生效。现在系统保留两处原句，等待租客选择。照片也有类似问题，上传成功只代表文件到了服务器。补证仍需归档并由用户核对，文件变化可能使原有材料失效。我们由此把核验重点从页面是否显示结果，转向结果能否追溯到仍然有效的依据。

## 当前状态

本机原型覆盖租客主流程、人工交接与规则运营。新版增加公开首页和授权后的模型风险审查。演示视频已按新版界面重新录制并整体 1.25 倍速；内容仍为合成演示。合成回归可以发现已知行为变化，无法证明真实合同准确率。上线前还要验证外发隐私、识别误差、独立备份恢复和可信时间戳。产品提供信息整理和风险提示，不构成法律意见。

依据见第 02 至 04 项。版本基线为 main 4c214bb，案例取自联调版演示说明。

## English summary

A tenant paid a deposit of 3,500 yuan. At checkout, the landlord proposes an 800 yuan charge for cleaning a wall. The tenant needs to know which clause supports the charge, what the wall looked like at move-in, and which parts of the claim remain disputed. LeaseGuard brings those questions together in a rental case. The working prototype connects contract review, evidence archiving, deposit reconciliation and preparation of a mediation packet.

In the recorded synthetic case, the tenant reviews provisions about repairs, ordinary wear and early termination. The tenant archives photographs by room and links the living room photograph to the cleaning claim. If the entire charge stands, the refund would be 2,700 yuan. If none of it stands, the refund would be 3,500 yuan. Showing both outcomes makes the disputed assumption visible. The tenant can confirm the calculation and export a watermarked packet. A counselor can review an authorized task, while the tenant decides whether to adopt the opinion.

Our Part II design proposed local document recognition, model extraction, versioned rules and model explanations. It also separated long operations from interactive requests. The implementation retains that separation through an independent worker that polls a PostgreSQL job table. This reduces the number of services needed for a classroom demonstration. It also makes the database a shared dependency for interactive work and background processing.

The current application can screen clauses locally. A tenant may inspect selected passages and authorize an additional model review. The server checks quotations against the local document and preserves the original rule results when the service fails. This design lets a tenant continue without a model connection. Filtering can miss identifying details, so the demonstration uses synthetic inputs throughout.

One experiment changed how we treat uncertainty. A contract and its supplement named different deposits. Choosing the first number produced a plausible calculation without establishing which agreement applied. The revised workflow keeps both quotations and waits for a choice. Another experiment showed why uploading a file cannot by itself establish support for a claim. Archiving and tenant review are separate events. A changed file can prevent export even when the arithmetic stays the same.

We replayed 75 synthetic examples from the integration branch against the current rule engine. Precision, recall and F1 each reached 1.0 on that set. An earlier model experiment matched expectations on four of five held-out examples. The tasks and datasets differ, so neither result estimates accuracy on real leases. The recordings also predate the latest homepage and review changes.

Before a pilot, we would test unfamiliar document layouts, verify provider retention policies and rehearse recovery of both database records and files. Independent timestamps and account recovery remain open work. The most useful result of this prototype is a way to show tenants exactly which assumptions they are confirming and when those assumptions need another review.
