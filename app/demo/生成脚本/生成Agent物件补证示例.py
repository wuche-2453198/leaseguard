from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parents[1] / "演示上传文件" / "03_Agent物件补证"
OUT.mkdir(parents=True, exist_ok=True)

pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
FONT = "STSong-Light"
W, H = A4
MARGIN = 46
NAVY = (20 / 255, 33 / 255, 61 / 255)
INK = (32 / 255, 33 / 255, 31 / 255)
MUTED = (0.42, 0.42, 0.40)
LINE = (0.82, 0.80, 0.76)
PAPER = (0.965, 0.957, 0.937)


def wrap(text: str, font_size: int, max_width: float) -> list[str]:
    lines: list[str] = []
    for raw in text.split("\n"):
        current = ""
        for ch in raw:
            if pdfmetrics.stringWidth(current + ch, FONT, font_size) <= max_width:
                current += ch
            else:
                lines.append(current)
                current = ch
        lines.append(current)
    return lines


def draw_lines(c, lines, x, y, size=11.5, leading=18, color=INK):
    c.setFillColorRGB(*color)
    c.setFont(FONT, size)
    for line in lines:
        c.drawString(x, y, line)
        y -= leading
    return y


def base_page(c, title: str, subtitle: str, tag: str):
    c.setFillColorRGB(*PAPER)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColorRGB(*NAVY)
    c.rect(0, H - 74, W, 74, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont(FONT, 9.5)
    c.drawString(MARGIN, H - 30, "租安 LeaseGuard · 合成演示材料")
    c.drawRightString(W - MARGIN, H - 30, "仅用于原型流程演示")
    c.setFont(FONT, 17)
    c.drawString(MARGIN, H - 56, title)
    c.setFillColorRGB(*MUTED)
    c.setFont(FONT, 9.5)
    c.drawString(MARGIN, H - 96, subtitle)
    c.setFillColorRGB(0.74, 0.75, 0.77)
    c.setFont(FONT, 9)
    c.drawRightString(W - MARGIN, H - 96, tag)
    # watermark
    c.saveState()
    c.translate(W / 2, H / 2)
    c.rotate(32)
    c.setFillColorRGB(0.88, 0.86, 0.82)
    c.setFont(FONT, 28)
    c.drawCentredString(0, 0, "合成演示 · 非真实证据")
    c.restoreState()
    # footer
    c.setStrokeColorRGB(*LINE)
    c.setLineWidth(0.7)
    c.line(MARGIN, 54, W - MARGIN, 54)
    c.setFillColorRGB(*MUTED)
    c.setFont(FONT, 8.2)
    c.drawString(MARGIN, 40, "本文件为合成演示材料，不构成真实合同、发票、权属证明或法律文件；不包含真实个人信息。")
    c.drawRightString(W - MARGIN, 40, "LeaseGuard Demo · SYN")


def paragraph(c, heading: str, body: str, y: float, size=11.5, leading=18) -> float:
    c.setFillColorRGB(*NAVY)
    c.setFont(FONT, 12)
    c.drawString(MARGIN, y, heading)
    y -= 20
    lines = wrap(body, size, W - 2 * MARGIN)
    return draw_lines(c, lines, MARGIN, y, size, leading) - 10


def field_table(c, rows: list[tuple[str, str]], y: float) -> float:
    label_w = 128
    row_h = 27
    x = MARGIN
    width = W - 2 * MARGIN
    for label, value in rows:
        c.setStrokeColorRGB(*LINE)
        c.setLineWidth(0.6)
        c.rect(x, y - row_h, width, row_h, stroke=1, fill=0)
        c.line(x + label_w, y - row_h, x + label_w, y)
        c.setFillColorRGB(*MUTED)
        c.setFont(FONT, 10)
        c.drawString(x + 8, y - 17, label)
        c.setFillColorRGB(*INK)
        c.drawString(x + label_w + 10, y - 17, value)
        y -= row_h
    return y - 16


def make_lease_card(c, title, subtitle, tag, rows, body_title, body, extra_title=None, extra_body=None):
    base_page(c, title, subtitle, tag)
    y = field_table(c, rows, H - 122)
    y = paragraph(c, body_title, body, y)
    if extra_title:
        y = paragraph(c, extra_title, extra_body, y)
    c.setFillColorRGB(*MUTED)
    c.setFont(FONT, 9)
    c.drawString(MARGIN, 76, "示例文件编号：" + tag)
    c.showPage()


def simple_pdf(name, title, subtitle, tag, rows, body_title, body, extra_title=None, extra_body=None):
    target = OUT / name
    target.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(target), pagesize=A4)
    c.setTitle(title)
    c.setAuthor("LeaseGuard Demo")
    make_lease_card(c, title, subtitle, tag, rows, body_title, body, extra_title, extra_body)
    c.save()
    print("wrote", name)


# 1. 完整上游租约
simple_pdf(
    "01_原房出租权限/完整上游租约.pdf",
    "上游租赁合同（合成演示件）",
    "对象：原房出租权限核对 · 完整上游租约",
    "SYN-LEASE-001",
    [
        ("出租人（甲方）", "示例产权人（合成）"),
        ("承租人（乙方）", "示例转租人（合成）"),
        ("房屋", "示范市示例区回访路 1 号 101 室（合成地址）"),
        ("租期", "2026-01-01 至 2026-12-31（合成）"),
        ("租金", "人民币 3,000 元 / 月（合成）"),
    ],
    "与转租限制相关的合成条款",
    "第五条 未经出租人书面同意，承租人不得将房屋全部或部分转租给第三人。\n"
    "第六条 承租人经书面同意转租的，应在转租前向出租人提交次承租人信息及转租期限。\n"
    "本件仅用于演示“原房出租权限”材料核对，不代表真实租约或真实授权。",
    "签署页（合成占位）",
    "出租人签字：示例签名占位        承租人签字：示例签名占位\n签署日期：2026 年 1 月 1 日（合成）",
)

# 2. 出租或转租授权
simple_pdf(
    "01_原房出租权限/出租或转租授权.pdf",
    "出租或转租授权书（合成演示件）",
    "对象：原房出租权限核对 · 出租或转租授权",
    "SYN-AUTH-001",
    [
        ("授权人", "示例产权人（合成）"),
        ("被授权人", "示例转租人（合成）"),
        ("房屋", "示范市示例区回访路 1 号 101 室（合成地址）"),
        ("授权范围", "同意在租期内转租，期限至 2026-12-31（合成）"),
        ("授权方式", "书面授权（合成演示件）"),
    ],
    "授权内容",
    "示例产权人同意示例转租人在上述房屋租期内将该房屋转租给第三人，"
    "转租期限不得超过原租赁合同剩余期限，并应保留转租合同及交接记录。",
    "授权人签署（合成占位）",
    "授权人签字：示例签名占位        日期：2026 年 1 月 2 日（合成）",
)

# 3. 原房权属证明
simple_pdf(
    "01_原房出租权限/对应房屋权属证明-原房.pdf",
    "对应房屋权属证明（原房 · 合成演示件）",
    "对象：原房出租权限核对 · 对应房屋权属证明",
    "SYN-OWN-OLD-001",
    [
        ("权属证明编号", "SYN-OWN-OLD-001（合成）"),
        ("房屋坐落", "示范市示例区回访路 1 号 101 室（合成地址）"),
        ("登记权利人", "示例产权人（合成，非真实姓名）"),
        ("房屋用途", "住宅（合成）"),
        ("备注", "原房 / 上游租赁对应房屋"),
    ],
    "使用说明",
    "本件为原型演示用合成权属证明，仅用于核对“原房出租权限”所需材料；"
    "不包含真实权利人姓名、证件号码、不动产登记编号或真实地址。",
    "核验提示（合成）",
    "示例编号：SYN-OWN-OLD-001        示例日期：2026 年 1 月 3 日",
)

# 4. 换房书面约定
simple_pdf(
    "02_换房与交接/换房书面约定.pdf",
    "换房书面约定（合成演示件）",
    "对象：换房与交接核对 · 换房书面约定",
    "SYN-RELOC-001",
    [
        ("当事人", "示例出租人（合成） / 示例承租人（合成）"),
        ("原房", "示范市示例区回访路 1 号 101 室（合成地址）"),
        ("新房", "示范市示例区回访路 1 号 202 室（合成地址）"),
        ("换房日期", "2026-09-24（合成）"),
        ("租金与押金", "自换房日起按新房约定计算，押金按原约定延续（合成）"),
    ],
    "换房约定",
    "双方同意自上述日期起将租赁房屋由原房调整至新房，原租赁合同其余条款继续适用；"
    "新房交接时应共同核对房屋状态、钥匙与水电表读数。",
    "签署页（合成占位）",
    "出租人签字：示例签名占位        承租人签字：示例签名占位\n日期：2026 年 9 月 24 日（合成）",
)

# 5. 换房交接记录
simple_pdf(
    "02_换房与交接/换房交接记录.pdf",
    "换房交接记录（合成演示件）",
    "对象：换房与交接核对 · 换房交接记录",
    "SYN-HANDOVER-RELOC-001",
    [
        ("交接日期", "2026-09-24（合成）"),
        ("原房", "示范市示例区回访路 1 号 101 室（合成地址）"),
        ("新房", "示范市示例区回访路 1 号 202 室（合成地址）"),
        ("钥匙", "原房钥匙 2 把已交回；新房钥匙 2 把已交付（合成记录）"),
        ("水电表", "原房 / 新房读数均为合成占位值"),
    ],
    "交接确认",
    "原房退租状态：合成演示为“基本完好”。\n"
    "新房入住状态：合成演示为“门锁完好、墙面完好”。\n"
    "双方确认以上仅为合成交接记录，不包含真实拍摄时间或真实签名。",
    "签署（合成占位）",
    "交房人签字：示例占位        接房人签字：示例占位",
)

# 6. 新房权属证明（内容与旧房不同，避免同 SHA-256）
simple_pdf(
    "02_换房与交接/对应房屋权属证明-新房.pdf",
    "对应房屋权属证明（新房 · 合成演示件）",
    "对象：换房与交接核对 · 对应房屋权属证明",
    "SYN-OWN-NEW-002",
    [
        ("权属证明编号", "SYN-OWN-NEW-002（合成）"),
        ("房屋坐落", "示范市示例区回访路 1 号 202 室（合成地址）"),
        ("登记权利人", "示例产权人（合成，非真实姓名）"),
        ("房屋用途", "住宅（合成）"),
        ("备注", "新房 / 换房后对应房屋"),
    ],
    "使用说明",
    "本件为原型演示用合成权属证明，仅用于核对“换房与交接”所需材料；"
    "与“原房权属证明”并非同一文件，文件内容与 SHA-256 均不同。",
    "核验提示（合成）",
    "示例编号：SYN-OWN-NEW-002        示例日期：2026 年 9 月 24 日",
)

# 7. 入住交接清单
simple_pdf(
    "03_换锁-入住物件/交接清单.pdf",
    "入住交接清单（合成演示件）",
    "对象：换锁 / 入住物件核对 · 交接清单",
    "SYN-CHECKLIST-001",
    [
        ("房屋", "示范市示例区回访路 1 号 101 室（合成地址）"),
        ("交接日期", "2026-01-05（合成）"),
        ("参与人", "示例出租人 / 示例承租人（合成）"),
        ("记录方式", "合成表格占位，不代表真实签字或真实拍摄时间"),
    ],
    "交接项目（合成）",
    "入户门与门锁：外观完好，钥匙 2 把（合成）。\n"
    "墙面与地面：入场时整体完好，客厅墙面有轻微使用痕迹（合成）。\n"
    "家具与设备：床、衣柜、空调、冰箱、洗衣机均在位（合成清单）。\n"
    "备注：如后续主张换锁费用，应另行提供维修凭证与费用明细。",
    "双方确认（合成占位）",
    "交房人：示例占位        承租人：示例占位",
)

# 8. 维修发票（模拟）
simple_pdf(
    "04_换锁-扣款主张/维修费用发票.pdf",
    "维修费用发票（合成演示件）",
    "对象：换锁 / 扣款主张核对 · 发票或维修凭证",
    "SYN-INV-001",
    [
        ("发票号码", "SYN-INV-001（合成，非真实发票）"),
        ("购买方", "示例承租人（合成）"),
        ("销售方", "示例维修服务部（合成）"),
        ("项目", "入户门锁更换（合成）"),
        ("价税合计", "人民币 300.00 元（合成）"),
    ],
    "发票说明",
    "本件为原型演示用模拟维修凭证，不构成真实发票、真实交易或真实付款证明；"
    "金额仅用于演示押金核算中的主张与证据关联。",
    "开票日期与签章（合成占位）",
    "开票日期：2026 年 9 月 25 日（合成）        销售方签章：示例占位",
)

# 9. 维修费用明细（模拟）
simple_pdf(
    "04_换锁-扣款主张/维修费用明细.pdf",
    "维修费用明细（合成演示件）",
    "对象：换锁 / 扣款主张核对 · 费用明细",
    "SYN-BREAKDOWN-001",
    [
        ("关联发票", "SYN-INV-001（合成）"),
        ("项目", "入户门锁更换（合成）"),
        ("费用合计", "人民币 300.00 元（合成）"),
        ("说明", "锁具 180 元 + 人工 120 元（合成）"),
    ],
    "费用分项（合成）",
    "1. 锁具材料费：180.00 元（合成）\n"
    "2. 上门与安装人工费：120.00 元（合成）\n"
    "合计：300.00 元（合成）\n"
    "本明细仅用于演示“费用明细”材料，不代表真实报价或真实支付。",
    "备注",
    "若用于扣款主张，请与“维修费用发票”一起作为同一条主张的支撑材料；"
    "仅完成用户核对不代表事实已经成立。",
)

# 10. 独立付款凭证（可选补充，用于付款类核对）
simple_pdf(
    "05_签约与付款/独立付款凭证.pdf",
    "独立付款凭证（合成演示件）",
    "对象：签约与付款核对 · 独立付款凭证",
    "SYN-PAY-001",
    [
        ("凭证编号", "SYN-PAY-001（合成）"),
        ("付款方", "示例承租人（合成）"),
        ("收款方", "示例出租人（合成）"),
        ("金额", "人民币 6,200.00 元（合成）"),
        ("用途", "租赁押金（合成付款凭证）"),
    ],
    "付款信息",
    "本件为原型演示用合成付款凭证，不代表真实转账、真实收款或真实银行流水；"
    "仅用于核对收款方、金额与用途。",
    "备注",
    "请勿将本件作为真实付款证明；真实付款记录应由用户自行从银行或支付平台获取。",
)

# 11. 完整签署合同（签约与付款核对）
simple_pdf(
    "05_签约与付款/完整签署合同.pdf",
    "完整签署合同（合成演示件）",
    "对象：签约与付款核对 · 完整签署合同",
    "SYN-SIGNED-001",
    [
        ("出租人（甲方）", "示例出租人（合成）"),
        ("承租人（乙方）", "示例承租人（合成）"),
        ("房屋", "示范市示例区回访路 1 号 101 室（合成地址）"),
        ("租期", "2026-03-18 至 2027-03-17（合成）"),
        ("租金与押金", "月租 3,500 元；押金 3,500 元（合成）"),
    ],
    "主要条款（与主流程合成合同一致）",
    "第三条 房屋的一切维修费用均由乙方承担，包括房屋主体结构和固定设施的维修。\n"
    "第四条 退租时自然损耗可从押金中扣除。\n"
    "第五条 如乙方提前解除合同，押金不予退还，并另行支付一个月租金作为违约金。",
    "签署页（合成占位）",
    "出租人签字：示例签名占位        承租人签字：示例签名占位\n"
    "签署日期：2026 年 3 月 18 日（合成）\n"
    "本件为合成演示用完整签署合同，不产生真实权利义务。",
)

# 12. 搬离通知（搬离与门锁核对）
simple_pdf(
    "06_搬离与门锁/搬离通知.pdf",
    "搬离通知（合成演示件）",
    "对象：搬离与门锁核对 · 搬离通知",
    "SYN-NOTICE-001",
    [
        ("通知人", "示例出租人（合成）"),
        ("接收人", "示例承租人（合成）"),
        ("房屋", "示范市示例区回访路 1 号 101 室（合成地址）"),
        ("要求搬离日期", "2026-09-30（合成）"),
        ("交接要求", "交回房屋钥匙并完成水电表读数核对（合成）"),
    ],
    "通知内容",
    "请承租人在上述日期前搬离并办理房屋交接，交回全部钥匙及门禁卡。\n"
    "如对搬离或换锁有异议，请通过原沟通渠道书面提出。\n"
    "本件仅为合成演示材料，不代表真实解除通知或真实法律行为。",
    "通知人签署（合成占位）",
    "通知人签字：示例签名占位        日期：2026 年 9 月 20 日（合成）",
)

# 13. 原始沟通记录（纯文本，搬离与门锁核对）
chat = """【合成演示 · 原始沟通记录】
说明：以下内容为原型演示用的合成对话，不包含真实姓名、电话、账号或地址。

2026-09-20 10:05  示例出租人：因房屋另有安排，请于 9 月 30 日前搬离，并交回钥匙。
2026-09-20 10:12  示例承租人：我这边合同还没到期，能再确认一下搬离时间和交接方式吗？
2026-09-20 10:20  示例出租人：可以先核对合同和入住时的门锁照片，再商量交接时间。
2026-09-21 09:30  示例出租人：如果配合换锁，需要提前约时间，并由双方确认交接清单。
2026-09-21 09:40  示例承租人：请把换锁安排发我，我会回复是否同意。

备注：本文件仅用于演示“搬离与门锁”的材料核对，不构成真实通知或真实聊天记录。
"""
(OUT / "06_搬离与门锁").mkdir(parents=True, exist_ok=True)
(OUT / "06_搬离与门锁" / "原始沟通记录.txt").write_text(chat, encoding="utf-8")
print("wrote 06_搬离与门锁/原始沟通记录.txt")

# ---------- PNG: 入住照片（换锁 / 门锁示意）----------
Wp, Hp = 1600, 1000
img = Image.new("RGB", (Wp, Hp), "#F6F4EF")
d = ImageDraw.Draw(img)
BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
REG = r"C:\Windows\Fonts\msyh.ttc"
# header
d.rectangle([0, 0, Wp, 118], fill="#14213D")
d.text((56, 28), "入住照片样例 · 入户门与门锁", font=ImageFont.truetype(BOLD, 40), fill="white")
d.text((56, 80), "换锁 / 入住物件核对 · 合成示意图（非真实照片）", font=ImageFont.truetype(REG, 23), fill="#C8D3E8")
# wall & floor
d.rectangle([0, 118, Wp, 860], fill="#E9E5DC")
d.rectangle([0, 860, Wp, Hp], fill="#D8D2C5")
for x in range(0, Wp, 80):
    d.line([(x, 118), (x, 860)], fill="#E0DCD2", width=1)
# door
d.rectangle([560, 230, 1080, 860], fill="#B99A72", outline="#7B6143", width=8)
d.rectangle([610, 290, 1030, 480], fill="#C9AC84", outline="#7B6143", width=4)
d.rectangle([610, 510, 1030, 800], fill="#C2A37B", outline="#7B6143", width=4)
d.rectangle([1000, 540, 1040, 620], fill="#5B4D3D")
# lock
d.ellipse([1035, 530, 1105, 600], fill="#D9DDE2", outline="#4B4F55", width=6)
d.ellipse([1057, 552, 1083, 578], fill="#4B4F55")
d.rectangle([1057, 575, 1083, 605], fill="#4B4F55")
# callout labels
def label(box, text, color="#14213D"):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=12, fill="#FFFDF8", outline=color, width=3)
    d.text((x0 + 16, y0 + 12), text, font=ImageFont.truetype(REG, 24), fill=color)

label((90, 220, 460, 290), "入户门：外观完好")
label((90, 330, 460, 400), "门锁：已更换（合成）")
label((1120, 500, 1510, 570), "门锁位置")
# arrow
d.line([(460, 365), (1030, 560)], fill="#D5382E", width=6)
d.polygon([(1030, 560), (1000, 535), (1005, 580)], fill="#D5382E")
# watermark
d.text((460, 900), "合成样例 · 非真实证据", font=ImageFont.truetype(BOLD, 34), fill="#8E8A80")
d.text((56, 950), "LeaseGuard Demo · 仅用于原型演示 · 不包含真实个人信息", font=ImageFont.truetype(REG, 22), fill="#6F6B62")
photo = OUT / "03_换锁-入住物件" / "入住照片-门锁.png"
photo.parent.mkdir(parents=True, exist_ok=True)
img.save(photo)
print("wrote", photo.relative_to(OUT))

print("\nGenerated files:")
for p in sorted(OUT.rglob("*")):
    if p.is_file():
        print(" ", p.relative_to(OUT), p.stat().st_size, "bytes")
