# 样稿图片与来源（`evidence/frontend/ui-options/assets/`）

> 这些图片**只用于界面样稿与视觉评审**，不是案件输入、不是真实证据，也不会被系统读取或上传。
> 样稿 HTML 中已标注「装饰示意图，非案件证据」。

| 文件 | 用途 | 来源 | 作者 | 许可 / 备注 |
|---|---|---|---|---|
| `entry-keys.jpg` | 进入界面左侧主图 | [Pexels photo 29871187](https://www.pexels.com/zh-cn/photo/29871187/) | Jakub Zerdzicki | [Pexels License](https://www.pexels.com/license/)：免费使用，不要求署名；不得单独转售/再分发原始图 |
| `entry-living.jpg` | 进入界面提示卡 / 客厅木地板缩略图 | [Pexels photo 35822328](https://www.pexels.com/photo/elegant-living-room-with-natural-light-and-cozy-decor-35822328/) | Lydia Griva | 同上（Pexels License） |
| `floor.jpg` | 押金核算「补充存证」样例图 | 项目自带合成样例（`DESIGN/ui/leaseline/png/ll-demo-movein-floor.jpg`） | 项目内部 | 合成样例，非真实照片 |

其他检索到但未采用的候选（供备选）：

- [Pexels 34933264](https://www.pexels.com/photo/modern-living-room-in-sleek-apartment-setting-34933264/)（现代客厅）
- [Pexels 35633297](https://www.pexels.com/photo/elegant-living-room-with-unique-lighting-fixture-35633297/)（客厅、灯具）
- [Pexels 1314549](https://www.pexels.com/zh-tw/photo/1314549/)
- [Pexels 34023907](https://www.pexels.com/photo/euro-banknotes-and-house-keys-concept-photo-34023907/)（钞票与钥匙）
- [Pexels 6928881](https://www.pexels.com/photo/a-black-pen-on-the-paper-6928881/)（纸与钢笔，Polina Tankilevitch）
- [Unsplash UBIqmkNE96M](https://unsplash.com/photos/a-person-is-holding-a-key-to-a-door-UBIqmkNE96M)（Unsplash，Jakub Żerdzicki）

## 落地注意

- 样稿阶段图片只存在 `evidence/`；**尚未**进入 `web/` 或构建产物。
- 若最终实现保留这些图片：需要 (1) 把图片放进 `web/public/` 并加同样的署名列；(2) 遵守 Pexels License 不单独转售原始图；(3) 如果课程/团队要求「全部合成素材」，可改用项目自绘 SVG 插画或项目自带 `floor.jpg` 替换，不影响布局。
- 合同正文、押金、扣款、复核意见等**仍全部为合成文本**；合同正文不使用任何图片 OCR 或真实合同。
