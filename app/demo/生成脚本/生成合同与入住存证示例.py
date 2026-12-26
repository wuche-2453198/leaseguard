from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import fitz

OUT = Path(__file__).resolve().parents[1] / "演示上传文件"
CONTRACTS = OUT / "01_合同审查"
PHOTOS = OUT / "02_入住存证照片"
FONT_REGULAR = next((p for p in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"] if Path(p).exists()), None)
FONT_BOLD = next((p for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"] if Path(p).exists()), None)
if not FONT_REGULAR or not FONT_BOLD:
    raise SystemExit("未找到中文字体，请安装 Noto Sans CJK 或微软雅黑后重试")

CONTRACT = """房屋租赁合同（合成演示文本 · 非真实合同）

出租方（甲方）：合成出租人
承租方（乙方）：合成承租人

第一条 租赁房屋位于示例市示例区回访路 1 号 101 室，租期一年，自 2026 年 3 月 18 日至 2027 年 3 月 17 日。
第二条 每月租金为人民币 3,500 元；押金为人民币 3,500 元，押金在退租验收后七日内返还。
第三条 房屋的一切维修费用均由乙方承担，包括房屋主体结构和固定设施的维修。
第四条 退租时自然损耗可从押金中扣除。
第五条 如乙方提前解除合同，押金不予退还，并另行支付一个月租金作为违约金。
"""

EVIDENCE = [
    ("01_玄关-入住照片.png", "玄关", "入户门、门框与门锁", "拍清门锁、门框边缘和开合范围", "#e9e4d8", "#cfc6b4", "#7c5a3c"),
    ("02_客厅-入住照片.png", "客厅", "墙面、地面、家具与设备", "从入口连续拍摄，保留已有划痕", "#e6e9e6", "#c9d0c8", "#4d6b5c"),
    ("03_卧室-入住照片.png", "卧室", "衣柜、床架、床垫与窗户", "打开柜门，记录内部和表面状态", "#ece4dd", "#d6c5b6", "#7a5648"),
    ("04_厨房-入住照片.png", "厨房", "台面、橱柜、水槽、灶具与冰箱", "记录台面缝隙、水槽和电器外观", "#e8ebee", "#c9d2d8", "#4a6478"),
    ("05_卫生间-入住照片.png", "卫生间", "洁具、淋浴、地漏与墙面缝隙", "近拍地漏和墙地砖接缝", "#e2eaec", "#c0d2d6", "#3f6a74"),
    ("06_阳台-入住照片-选拍.png", "阳台", "门窗、护栏、地面与排水", "记录玻璃、锁扣、护栏和排水口", "#edf0e6", "#d3dbc4", "#5c6e43"),
]


def write_contract_files() -> None:
    CONTRACTS.mkdir(parents=True, exist_ok=True)
    (CONTRACTS / "主流程合同-3500元.txt").write_text(CONTRACT, encoding="utf-8")

    # PDF：用 PyMuPDF 内嵌 TrueType 中文字体（含 ToUnicode），保证 pypdf 能正确抽取文字（演示 PDF 上传路径）
    ttf = next((p for p in [r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttf", "/usr/share/fonts/truetype/arphic/uming.ttc"] if Path(p).exists()), None)
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    y = 86
    for index, line in enumerate(CONTRACT.splitlines()):
        if not line.strip():
            y += 12
            continue
        page.insert_text((62, y), line, fontname="F0", fontfile=ttf, fontsize=15 if index == 0 else 10.5)
        y += 28
    page.insert_text((62, 790), "仅用于 LeaseGuard 原型演示，非真实合同。", fontname="F0", fontfile=ttf, fontsize=8)
    doc.subset_fonts()
    doc.save(CONTRACTS / "主流程合同-3500元.pdf")
    doc.close()

    # 合同图片：走 OCR 演示路径（图片识别可能有误差，优先推荐 txt/PDF）
    width, height = 1240, 1654
    img = Image.new("RGB", (width, height), "#fffdf8")
    d = ImageDraw.Draw(img)
    title_font = ImageFont.truetype(FONT_BOLD, 42)
    body_font = ImageFont.truetype(FONT_REGULAR, 30)
    small_font = ImageFont.truetype(FONT_REGULAR, 22)
    d.rectangle([0, 0, width, 18], fill="#14213d")
    title = "房屋租赁合同（合成演示文本 · 非真实合同）"
    d.text((90, 96), title, font=title_font, fill="#14213d")
    d.line([90, 164, width - 90, 164], fill="#ddd9cf", width=2)
    y = 202
    for line in CONTRACT.splitlines()[2:]:
        if not line.strip():
            y += 18
            continue
        # 简单换行
        current = ""
        for ch in line:
            if d.textlength(current + ch, font=body_font) > width - 180:
                d.text((90, y), current, font=body_font, fill="#24231f")
                y += 52
                current = ch
            else:
                current += ch
        if current:
            d.text((90, y), current, font=body_font, fill="#24231f")
            y += 52
    d.text((90, height - 88), "仅用于 LeaseGuard 原型演示，非真实合同；图片识别可能有误差。", font=small_font, fill="#6b6b66")
    img.save(CONTRACTS / "主流程合同-3500元.png")


def draw_room(draw: ImageDraw.ImageDraw, area: str, wall: str, floor: str, accent: str) -> None:
    w, h = 1200, 800
    # 墙面 / 地面 / 踢脚线
    draw.rectangle([0, 0, w, 500], fill=wall)
    draw.rectangle([0, 500, w, h], fill=floor)
    draw.line([0, 500, w, 500], fill="#9b968b", width=3)
    if area == "玄关":
        draw.rectangle([430, 160, 760, 620], outline=accent, width=10)       # 门框
        draw.rectangle([462, 192, 728, 620], fill="#f7f4ee", outline="#b9b2a4", width=4)
        draw.ellipse([688, 410, 710, 432], fill=accent)                      # 门锁
        draw.rectangle([330, 620, 850, 640], fill="#b8b0a2")                 # 门槛
    elif area == "客厅":
        draw.rectangle([120, 220, 400, 430], fill="#ffffff", outline=accent, width=6)  # 窗
        draw.line([260, 220, 260, 430], fill=accent, width=4)
        draw.rounded_rectangle([430, 430, 860, 600], radius=22, fill=accent)          # 沙发
        draw.rounded_rectangle([470, 380, 600, 470], radius=14, fill="#f3efe6")
        draw.rounded_rectangle([640, 380, 820, 470], radius=14, fill="#f3efe6")
        draw.rectangle([570, 600, 720, 630], fill="#8b8172")
        for i in range(1, 6):                                                          # 地板缝
            draw.line([i * 200, 640, i * 200 - 40, 790], fill="#a79f90", width=2)
    elif area == "卧室":
        draw.rectangle([140, 390, 480, 600], fill="#ffffff", outline=accent, width=6)  # 床
        draw.rectangle([140, 360, 480, 420], fill=accent)
        draw.rectangle([170, 300, 260, 380], fill="#f7f4ee", outline="#b9b2a4", width=3)
        draw.rectangle([800, 170, 1080, 600], outline=accent, width=7)                 # 衣柜
        draw.line([940, 170, 940, 600], fill=accent, width=4)
        draw.rectangle([860, 380, 890, 420], fill=accent)
        draw.rectangle([995, 380, 1025, 420], fill=accent)
        draw.rectangle([80, 200, 300, 300], fill="#ffffff", outline="#b9b2a4", width=4)
    elif area == "厨房":
        draw.rectangle([80, 420, 1120, 480], fill="#d9d4c8")                          # 台面
        draw.rectangle([120, 480, 1080, 620], fill=accent)                            # 橱柜
        for i in range(5):
            draw.rectangle([150 + i * 190, 500, 310 + i * 190, 600], fill="#f3efe6", outline="#b9b2a4", width=2)
        draw.rectangle([180, 380, 360, 420], fill="#bfc7cc", outline="#6f7c86", width=3)  # 水槽
        draw.rectangle([520, 380, 700, 420], fill="#3a3a3a")                          # 灶具
        draw.ellipse([550, 388, 590, 410], outline="#d9d0c0", width=3)
        draw.ellipse([630, 388, 670, 410], outline="#d9d0c0", width=3)
        draw.rounded_rectangle([900, 150, 1080, 620], radius=16, fill="#f1f2f3", outline="#98a2aa", width=5)  # 冰箱
        draw.line([900, 380, 1080, 380], fill="#98a2aa", width=4)
        draw.rectangle([80, 140, 420, 310], fill="#ffffff", outline=accent, width=5)  # 吊柜
        draw.line([250, 140, 250, 310], fill=accent, width=3)
    elif area == "卫生间":
        for x in range(0, w, 150):
            draw.line([x, 0, x, 780], fill="#b9cbd0", width=2)
        for y in range(0, h, 150):
            draw.line([0, y, w, y], fill="#b9cbd0", width=2)
        draw.rectangle([120, 180, 460, 560], outline=accent, width=8)                 # 淋浴区
        draw.ellipse([250, 140, 330, 220], fill="#cfd8dc", outline=accent, width=6)   # 花洒
        draw.line([290, 220, 290, 300], fill=accent, width=8)
        draw.rectangle([620, 330, 820, 470], fill="#ffffff", outline="#98a2aa", width=5)  # 台盆
        draw.ellipse([680, 360, 760, 440], fill="#e5eef0", outline="#98a2aa", width=4)
        draw.rounded_rectangle([900, 300, 1080, 620], radius=40, fill="#ffffff", outline="#98a2aa", width=5)  # 马桶
        draw.rounded_rectangle([930, 250, 1050, 330], radius=16, fill="#ffffff", outline="#98a2aa", width=5)
        draw.rectangle([540, 690, 660, 720], fill="#8e9aa0", outline=accent, width=3)  # 地漏
    else:  # 阳台
        draw.rectangle([0, 170, w, 470], fill="#eef3f6", outline="#b9c5cb", width=8)  # 玻璃
        for x in [150, 300, 450, 600, 750, 900, 1050]:
            draw.line([x, 170, x, 470], fill="#b9c5cb", width=3)
        draw.line([60, 470, 1140, 470], fill=accent, width=10)                         # 护栏
        for x in [100, 300, 500, 700, 900, 1100]:
            draw.line([x, 470, x, 600], fill=accent, width=8)
        draw.line([60, 600, 1140, 600], fill=accent, width=10)
        draw.rectangle([520, 690, 680, 725], fill="#8e9aa0", outline=accent, width=3)  # 地漏


def write_evidence_files() -> None:
    PHOTOS.mkdir(parents=True, exist_ok=True)
    w, h = 1200, 800
    title_font = ImageFont.truetype(FONT_BOLD, 44)
    body_font = ImageFont.truetype(FONT_REGULAR, 28)
    small_font = ImageFont.truetype(FONT_REGULAR, 22)
    badge_font = ImageFont.truetype(FONT_BOLD, 24)
    for filename, area, label, hint, wall, floor, accent in EVIDENCE:
        img = Image.new("RGB", (w, h), wall)
        d = ImageDraw.Draw(img)
        draw_room(d, area, wall, floor, accent)
        # 顶部半透明合成标识
        d.rounded_rectangle([w - 430, 28, w - 28, 84], radius=14, fill=(20, 33, 61, 230))
        d.text((w - 402, 40), "合成样例 · 非真实证据", font=badge_font, fill="#ffffff")
        # 底部标签卡
        d.rounded_rectangle([40, 590, 900, 772], radius=18, fill="#ffffffee", outline="#ddd9cf", width=2)
        d.text((68, 612), f"合成存证样例 · {area}", font=title_font, fill="#14213d")
        d.text((68, 674), label, font=body_font, fill="#24231f")
        d.text((68, 718), f"{hint} · 仅用于原型演示", font=small_font, fill="#6b6b66")
        d.text((68, 750), "模拟拍摄时间：2026-03-18 10:00", font=small_font, fill="#6b6b66")
        img.save(PHOTOS / filename)


if __name__ == "__main__":
    write_contract_files()
    write_evidence_files()
    print("generated:", len(list(CONTRACTS.glob("*"))) + len(list(PHOTOS.glob("*"))), "files")
