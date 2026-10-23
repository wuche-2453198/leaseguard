# 合并审核报告 Merge Review — v1.1 定稿 + UI V2

> 审核时间：2026-10-23 17:00（Asia/Shanghai）· 审核人：Lead
> 合并对象：`main`（v1.1 定稿，`4c53de9`）+ 分支 `ui-v2`（UI V2 设计，`3b32b8e`）
> **合并提交：`d7c5847`（--no-ff）**

## 1. 合并目的

把已完成的 **UI V2**（7 屏原型、`DESIGN.md` v2、SRS 第 8 章源文件）并入 v1.1 定稿主线，同时**不破坏 v1.1 定稿 PDF/DOCX**（141 页，Windows Word 构建）与既有提交/评审材料。

## 2. 冲突与解决

| 冲突文件 | 类型 | 解决 |
|---|---|---|
| `SRS/LeaseGuard-SRS-v1.0.pdf` | modify/delete（v1.1 已删除 v1.0） | **保留删除**；v1.0 历史仍在 git 历史中 |
| `SRS/LeaseGuard-SRS-v1.1.docx` | 二进制冲突（rename 检测） | **保留 HEAD 的 v1.1 定稿** |
| `dist/LeaseGuard-SRS-v1.0.pdf` | modify/delete | 保留删除 |
| `dist/LeaseGuard-SRS-v1.1.docx` | 二进制冲突 | 保留 HEAD 的 v1.1 定稿 |
| `SRS/README.md` | 文本冲突 | 合并：v1.1 定稿说明 + UI V2 更新注记（明确 PDF 未重建） |
| 审核报告 `.docx/.pdf` | ui-v2 重新生成覆盖 | **恢复 HEAD（v1.1）版本**，审核结论不随 UI 改动 |
| `dist/*.zip` | 二进制差异 | 合并后**重新打包**（脚本已更新 v1.1 命名） |

## 3. 合并结果

| 项 | 结果 |
|---|---|
| SRS 定稿 PDF | `SRS/LeaseGuard-SRS-v1.1.pdf`，**141 页**，md5 `c04bc262da084313bf8305f3e029daef`（与合并前一致） |
| SRS 定稿 DOCX | `SRS/LeaseGuard-SRS-v1.1.docx`，保留 HEAD 版本 |
| UI 原型 | `SRS/mockups/`：7 屏 HTML/CSS + 7 张 PNG（3200×2000）+ `DESIGN.md` v2 + `README.md` |
| 第 8 章源文件 | 已更新为 UI V2 描述（monochrome / 14 项 / ¥1,850 / 9/14 等） |
| 提交包 | `dist/` 8 个文件，3 个 zip 全部通过 `unzip -t` |
| 工具链 | `tools/make_submission_zip.sh` 更新为 v1.1；`tools/build_v11.py`、`polish_docx.py` 保留 |
| 阶段说明 | `STATUS.md`、根 `README.md`、`SRS/README.md`、`build-manifest.md` 增加「UI V2 已并入、PDF 待重建」注记 |

## 4. 验证结果（合并后实测）

| 检查 | 结果 |
|---|---|
| v1.1 PDF 未被改动 | md5 与合并前一致；141 页；22 张图 |
| 目录页码 | 133 / 133 命中（PyMuPDF 逐条比对） |
| 页脚 | 140 / 140（p2–141，格式 `第X 页/ 共141 页`；封面无页脚） |
| mockups PNG | 7/7 存在，均 3200×2000 |
| 合并冲突标记 | `<<<<<<<`/`>>>>>>>` 残留 **0** |
| zip 完整性 | modelling / sources / supplementary 均 OK |
| 工作区 | 合并提交后干净（`brand/` 为单独待提交资产） |

## 5. 已知差异与风险

### P1（提交前需决策）：v1.1 PDF 第 8 章仍是旧设计

- **证据**：v1.1 PDF 文本中「四张统计卡」出现 2 次、「monochrome」0 次；PDF 内嵌第 8 章配图为旧版 7 屏（22 图总数与旧版一致）。
- **原因**：v1.1 定稿由 Windows Word 构建（141 页）；本机 macOS 无法复现 Word 分页（LibreOffice 重排约 179 页），不能在本地安全重建。
- **收尾路径（二选一）**：
  1. **推荐**：在 Windows 上运行 `python tools/build_v11.py`（两遍 TOC + Word 导出），让 v1.1 PDF 拾取 UI V2 的图与第 8 章文字，再复跑 `python tools/check_srs.py`；预计页数 141–143。
  2. 若今天直接提交：以 v1.1 PDF 为准，`mockups/` 作为独立「UI 原型」提交件；需在提交说明中接受 SRS 第 8 章配图与 mockups 的版本差（不建议，评审可能注意到）。

### P2（记录）：审核报告/评审材料为历史版本

- 审核报告与 `review/` 下材料保留 v1.1 定稿时的口径与 md5（如 95.5 分、141 页），不随 UI V2 重写；属于历史记录。

## 6. 审核结论

- **合并操作：通过**。v1.1 定稿 PDF/DOCX 完整保留，UI V2 源文件与第 8 章已并入，冲突全部有据解决。
- **可直接提交状态：未完全达成**，唯一阻断为 **P1 图文版本差**（PDF 第 8 章旧版 vs mockups V2）。
- **建议**：在 Windows 重建 v1.1 PDF（`python tools/build_v11.py`）后，再执行 `bash tools/make_submission_zip.sh` 并复核 TOC/页脚/图片；随后即可提交。

## 7. 复现验证命令

```bash
md5 -q SRS/LeaseGuard-SRS-v1.1.pdf        # c04bc262da084313bf8305f3e029daef
pdfinfo SRS/LeaseGuard-SRS-v1.1.pdf | grep Pages   # 141
python3 - <<'PY'  # 可选：PyMuPDF 复核 TOC/页脚
import fitz,re
d=fitz.open('SRS/LeaseGuard-SRS-v1.1.pdf')
print(len(d), sum(1 for p in d if re.search(r'第\s*\d+\s*页',p.get_text())))
PY
unzip -t dist/LeaseGuard-modelling-and-mockups.zip
```
