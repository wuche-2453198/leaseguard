# 第三阶段开发约定

先读 [开发指南](DEVELOPMENT.md) 和 [接口约定](contracts/README.md)。以用户指定的模块为本次改动边界。保留 Part II 作为对照，不改旧原型来通过新版本的测试。

- 前端维护 `web/`，后端维护 `leaseguard/` 与 `tests/`，Agent 编排维护 `agent/` 与其测试。共享结构在 `contracts/review.py`，页面只调用 HTTP 接口。按方向运行 `uv run --locked python scripts/isolated.py frontend`、`backend` 或 `agent`。
- 输入仅用合成信息。不要提交真实合同、照片、密钥、运行数据库和本地课程原件。联调路径不读取预期答案，服务端检查版本、金额、存证和确认。
- 接口变更后同步生成 OpenAPI 与 TypeScript 声明，补一条成功场景和一条失败场景。不要手改生成文件。
- 先运行受影响模块测试，跨模块变更再跑完整检查。记录实际命令、失败原因与复测，不把自动化结果记作成员人工评审、可用性研究或生产指标。
- 做实验时把输入、对照和关键取舍放到本方向的 `evidence/` 子目录。没有实际参与记录的姓名、贡献比例和反馈不代填。
