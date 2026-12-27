"""Homepage acceptance checks for the 2026-12-27 usability fixes (HP-01..HP-08).

Run with the Vite dev server at http://127.0.0.1:5173/.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5173/"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = Path("reports/homepage-2026-12-27-fixes/verify-output")
OUT.mkdir(parents=True, exist_ok=True)

ME_UNAUTH = {"authenticated": False, "user": None, "csrf_token": None}

failures: list[str] = []
notes: dict = {}


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name} -- {detail}")
        failures.append(f"{name}: {detail}")


def compact(text: str) -> str:
    return re.sub(r"[\s：:，,。；;、·\u00a0]", "", text)


HEADING_LINES_JS = """(el) => {
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const lines = [];
  let line = '';
  let lastTop = null;
  let node;
  while ((node = walker.nextNode())) {
    for (let i = 0; i < node.textContent.length; i++) {
      const ch = node.textContent[i];
      const r = document.createRange();
      r.setStart(node, i);
      r.setEnd(node, i + 1);
      const rect = r.getBoundingClientRect();
      if (rect.width === 0 && rect.height === 0) continue;
      const top = Math.round(rect.top);
      if (lastTop === null) lastTop = top;
      if (Math.abs(top - lastTop) > 3) { lines.push(line); line = ''; lastTop = top; }
      line += ch;
    }
  }
  if (line) lines.push(line);
  return lines.map((row) => row.trim()).filter(Boolean);
}"""

HEADING_GROUPS = [
    (".home-section-head h2", ["同一", "证据来源", "争辩", "张江一居室", "退租", "每一步都由你确认"]),
    (".home-contrast-col h2", ["争议", "来源可查"]),
    (".home-photo-copy h3", ["分离", "决定"]),
    (".home-navy-head h2", ["每一步都由你确认"]),
    (".home-closing-card h2", ["案卷"]),
    (".home-risk-head h3", ["维修责任转嫁"]),
]


def heading_check(page, width: int) -> None:
    for selector, tokens in HEADING_GROUPS:
        loc = page.locator(selector)
        for index in range(loc.count()):
            el = loc.nth(index)
            lines = el.evaluate(HEADING_LINES_JS)
            joined = "".join(lines)
            for token in tokens:
                if token in joined:
                    if not any(token in line for line in lines):
                        check(f"HP-05 {width}px 标题不拆词『{token}』", False, f"{selector}#{index} lines={lines}")
            if index == 0 or True:
                notes.setdefault(f"headings-{width}", []).append({"selector": selector, "index": index, "lines": lines})


def set_mock_routes(page, me_payload: dict, cases: list | None = None) -> None:
    page.route(
        "**/api/auth/me",
        lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(me_payload)),
    )
    if cases is not None:
        page.route(
            "**/api/cases",
            lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(cases)),
        )
        page.route(
            "**/api/audit",
            lambda route: route.fulfill(status=200, content_type="application/json", body="[]"),
        )
        page.route(
            "**/api/v1/counselors",
            lambda route: route.fulfill(status=200, content_type="application/json", body="[]"),
        )
        page.route(
            re.compile(r".*/api/v1/cases/[^/]+/access$"),
            lambda route: route.fulfill(status=200, content_type="application/json", body="[]"),
        )


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])

        # ------------------------------------------------------------------
        # 1. Public homepage checks at desktop size
        # ------------------------------------------------------------------
        print("\n== 公开首页（1435px） ==")
        ctx = browser.new_context(viewport={"width": 1435, "height": 878}, color_scheme="light", locale="zh-CN")
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        set_mock_routes(page, ME_UNAUTH)
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(700)

        title = page.title()
        check("首页 title", title == "租安 LeaseGuard · 面向个人住宅租客的证据与押金核算工作台", title)
        check("首页 h1", page.locator("h1").inner_text().replace("\n", "") == "签约先看清条款，退租算清每一笔押金。")
        check("公开首页无 pageerror", not errors, str(errors[:2]))

        # HP-01 single source of truth
        print("\n== HP-01 示例合同条款一致性 ==")
        page.locator("#workflow-tour .home-tour-tab", has_text="合同审查").click()
        page.wait_for_timeout(120)
        review_text = page.locator("#workflow-tour .home-tour-stage").inner_text()
        clause5 = page.locator(".home-clause-focus").inner_text()
        clause6_raw = page.locator(".home-clause-ref").inner_text()
        clause6 = clause6_raw.replace("押金核算引用", "").strip()
        check("合同审查含第五条高风险原文", "一切维修费用均由乙方承担" in clause5, clause5[:80])
        check("合同审查展示第六条全文", "因乙方使用不当造成房屋或设施损坏" in clause6 and "入住验收记录与维修票据为准" in clause6, clause6[:80])
        sixth_compact = compact("合同" + clause6)
        check("第六条文本可作为统一数据源", sixth_compact.startswith("合同第六条因乙方使用不当"), sixth_compact[:60])

        page.locator("#workflow-tour .home-tour-tab", has_text="押金核算").click()
        page.wait_for_timeout(120)
        deposit_text = page.locator("#workflow-tour .home-tour-stage").inner_text()
        check("押金核算引用同一条第六条全文", sixth_compact in compact(deposit_text), compact(deposit_text)[:160])
        check("押金核算不再出现第五条矛盾依据", "第五条" not in deposit_text or "修订" in deposit_text, deposit_text[:160])
        check("旧矛盾文案已移除", "因承租人原因造成损坏的，可据实扣减" not in page.locator("body").inner_text())

        page.locator("#workflow-tour .home-tour-tab", has_text="争议材料").click()
        page.wait_for_timeout(120)
        dispute_text = page.locator("#workflow-tour .home-tour-stage").inner_text()
        check("争议材料引用合同第六条", "合同第六条" in dispute_text and "第五条" not in dispute_text, dispute_text[:200])
        page.locator(".home-dispute-channels .home-channel-pill", has_text="小额诉讼").click()
        page.wait_for_timeout(120)
        dispute_small = page.locator("#workflow-tour .home-tour-stage").inner_text()
        check("小额诉讼请求方向引用第六条", "合同第六条约定" in dispute_small and "第五条" not in dispute_small, dispute_small[:220])
        page.locator(".home-dispute-channels .home-channel-pill", has_text="12315").click()
        page.wait_for_timeout(100)

        walkthrough_text = page.locator("#case-walkthrough").inner_text()
        dossier_text = page.locator(".home-dossier-sheet").inner_text()
        check("示例推演默认选项引用第六条", "示例默认：合同第六条 + 客厅存证" in walkthrough_text)
        check("示例推演不再出现第五条", "第五条" not in walkthrough_text, walkthrough_text[:200])
        check("Hero 案卷墙面依据为第六条", "有合同第六条依据" in dossier_text, dossier_text[:200])
        check("Hero 案卷同时保留第五条风险入口", "定位至第五条维修责任风险" in dossier_text)
        check("风险卡说明第五条与第六条关系", "第六条已约定" in review_text and "第五条" in review_text)

        # HP-03 defensive copy + disclosure checks
        print("\n== HP-03 防御性文案清理 ==")
        body_text = page.locator("body").inner_text()
        banned_copy = [
            "合成示例",
            "非真实案件",
            "不代为",
            "不承诺",
            "不构成法律意见",
            "不提供法律意见",
            "不代表第三方",
            "当前本地记录时间",
            "永久禁用",
            "数据主权",
            "授权内自动",
        ]
        for phrase in banned_copy:
            check(f"页面不含『{phrase}』", phrase not in body_text, f"found at {body_text.find(phrase)}")
        check("页脚为版权行", "© 2026 租安 LeaseGuard" in page.locator(".home-footer-bottom").inner_text(), page.locator(".home-footer-bottom").inner_text())
        check("Hero 第三卖点无免责句", "不代提交" not in page.locator(".home-hero-facts").inner_text())

        # FAQ content, expanding each item
        faq_texts = []
        triggers = page.locator(".home-faq-trigger")
        for i in range(triggers.count()):
            if triggers.nth(i).get_attribute("aria-expanded") != "true":
                triggers.nth(i).click()
                page.wait_for_timeout(120)
            faq_texts.append(page.locator(".home-faq-body").inner_text())
        for phrase in ["不代为", "不承诺", "法律意见", "合成示例", "非真实案件", "不代表第三方"]:
            check(f"FAQ 不含『{phrase}』", all(phrase not in t for t in faq_texts), str([t[:40] for t in faq_texts if phrase in t]))
        check("FAQ 第 5 题直接回答是示例案件", faq_texts[4].startswith("是示例案件"), faq_texts[4])
        check("FAQ 第 3 题不再声明不代表可信时间戳", "不代表第三方" not in faq_texts[2] and "SHA-256" in faq_texts[2])

        # technical details block
        page.locator(".home-tech-details summary").click()
        page.wait_for_timeout(200)
        details_text = page.locator(".home-tech-details").inner_text()
        check("技术细节展开含四层授权", "四层授权边界" in details_text and "由你决定" in details_text, details_text[:120])
        check("技术细节无永久禁用", "永久禁用" not in details_text and "不代为" not in details_text)
        check("技术细节含模型审查三道控制", "模型审查前的三道控制" in details_text)
        page.locator(".home-tech-details summary").click()
        page.wait_for_timeout(150)
        check("技术细节默认收起可关闭", page.locator(".home-tech-details").get_attribute("open") is None)

        # HP-06 tenant language & page metrics
        print("\n== HP-06 页面长度 / 术语 / 结构 ==")
        page.evaluate(
            """() => {
              const clone = document.body.cloneNode(true);
              clone.querySelectorAll('#faq, details, script, style').forEach((el) => el.remove());
              window.__mainText = clone.innerText;
            }"""
        )
        main_text = page.evaluate("window.__mainText")
        banned_jargon = ["SHA-256", "哈希", "脱敏", "数据主权", "永久禁用", "授权内自动", "PDF 解析", "规则引擎", "核对附录"]
        for term in banned_jargon:
            check(f"主内容（FAQ/技术细节之外）不含『{term}』", term not in main_text, main_text[max(0, main_text.find(term) - 40):main_text.find(term) + 40])
        support_line = page.locator(".home-support-line").count()
        check("配套模块压缩为一行", support_line == 1, str(support_line))

        # HP-08 static metadata
        print("\n== HP-08 元信息 ==")
        raw = urllib.request.urlopen(BASE, timeout=5).read().decode("utf-8")
        checks = {
            "静态 title": "<title>租安 LeaseGuard · 面向个人住宅租客的证据与押金核算工作台</title>" in raw,
            "meta description": 'name="description"' in raw and raw.count('name="description"') == 1,
            "og:title": 'property="og:title"' in raw,
            "og:description": 'property="og:description"' in raw,
            "og:image": 'property="og:image"' in raw and "og-cover.png" in raw,
            "og:url": 'property="og:url"' in raw,
            "og:type": 'property="og:type"' in raw,
            "twitter:card": 'name="twitter:card"' in raw,
            "twitter:image": 'name="twitter:image"' in raw,
            "canonical": 'rel="canonical"' in raw,
            "color-scheme meta (light only)": 'name="color-scheme" content="light only"' in raw,
            "supported-color-schemes meta (only light)": 'name="supported-color-schemes" content="only light"' in raw,
        }
        for name, ok in checks.items():
            check(f"index.html {name}", ok)
        og_resp = page.request.get(BASE + "og-cover.png")
        check("og-cover.png 可访问", og_resp.status == 200 and og_resp.headers.get("content-type", "").startswith("image/png"), str(og_resp.status))
        og_path = Path("app/public/og-cover.png")
        check("og-cover.png 存在且 >100KB", og_path.exists() and og_path.stat().st_size > 100_000, str(og_path.stat().st_size if og_path.exists() else "missing"))

        # HP-07 interactive explanation
        print("\n== HP-07 示例推演动态解释 ==")
        claim_blocks = page.locator(".home-interactive-claim")
        wall_buttons = claim_blocks.nth(0).locator(".home-toggle-group button")
        curtain_buttons = claim_blocks.nth(1).locator(".home-toggle-group button")

        def ledger() -> tuple[str, str, str]:
            head = page.locator(".home-live-ledger-head strong").inner_text()
            explain = page.locator(".home-live-explain").inner_text()
            breakdown = page.locator(".home-live-breakdown").inner_text()
            return head, explain, breakdown

        def reset_demo() -> None:
            reset = page.locator(".home-reset-demo")
            if reset.count():
                reset.click()
                page.wait_for_timeout(120)

        # default
        head, explain, breakdown = ledger()
        check("默认区间 ¥8,200 – ¥10,000", "¥8,200 – ¥10,000" in head, head)
        check("默认解释含 ¥300 并给出窗帘原因", "未计入扣减项（¥300）" in explain and "窗帘清洗费缺乏合同依据与退租存证" in explain, explain)
        check("默认解释不移除旧固定句", "因缺乏合同依据或存证" not in explain, explain)

        # wall -> natural wear
        wall_buttons.nth(1).click()
        page.wait_for_timeout(120)
        head, explain, breakdown = ledger()
        check("墙面按自然损耗：区间 ¥10,000 – ¥10,000", "¥10,000 – ¥10,000" in head, head)
        check("墙面按自然损耗：解释写自然损耗", "未计入扣减项（¥2,100）" in explain and "墙面修复费属自然损耗" in explain, explain)
        check("墙面按自然损耗：解释不再只写缺依据", "因缺乏合同依据或存证" not in explain, explain)

        # curtain also supported -> excluded 1800
        curtain_buttons.nth(1).click()
        page.wait_for_timeout(120)
        head, explain, breakdown = ledger()
        check("仅墙面不计入：区间 ¥9,700 – ¥10,000", "¥9,700 – ¥10,000" in head, head)
        check("仅墙面不计入：解释 ¥1,800 且仅指墙面", "未计入扣减项（¥1,800）" in explain and "墙面修复费属自然损耗" in explain and "窗帘清洗费" not in explain, explain)

        # both supported -> no excluded sentence
        wall_buttons.nth(0).click()
        page.wait_for_timeout(120)
        head, explain, breakdown = ledger()
        check("两项均计入：区间 ¥7,900 – ¥10,000", "¥7,900 – ¥10,000" in head, head)
        check("两项均计入：隐藏未计入解释句", "未计入扣减项" not in explain and "（¥0）" not in explain, explain)
        check("两项均计入：算式正确", "¥10,000 − ¥2,100 = 参考下限 ¥7,900" in explain, explain)
        check("两项均计入：未计入扣减显示 ¥0", "¥0" in breakdown, breakdown)

        reset_demo()
        head, explain, _ = ledger()
        check("恢复默认示例", "¥8,200 – ¥10,000" in head and "未计入扣减项（¥300）" in explain and page.locator(".home-reset-demo").count() == 0, head)

        # tour evidence + remaining regression
        print("\n== 其他交互回归 ==")
        page.locator("#workflow-tour .home-tour-tab", has_text="入住存证").click()
        page.wait_for_timeout(120)
        evidence_text = page.locator("#workflow-tour .home-tour-stage").inner_text()
        check("入住存证面板结构正常", "六大区域入住存证清单" in evidence_text and "归档校验记录与原件导出包" in evidence_text and "SHA-256" not in evidence_text, evidence_text[:160])
        page.locator("#workflow-tour .home-tour-tab", has_text="合同审查").click()
        page.wait_for_timeout(120)
        copy_btn = page.locator(".home-copy-btn")
        copy_btn.click()
        page.wait_for_timeout(200)
        check("复制建议表述有反馈", "已复制示例" in copy_btn.inner_text(), copy_btn.inner_text())

        page.locator(".home-live-channel-tabs button", has_text="人民调解").click()
        page.wait_for_timeout(100)
        check("推演通道切换", "住宅租赁押金争议调解申请" in page.locator(".home-live-channel-detail").inner_text())

        # anchor navigation
        for label, target in [("四条线路", "workflow-tour"), ("示例推演", "case-walkthrough"), ("适用阶段", "lifecycle"), ("隐私与数据", "boundaries"), ("常见疑问", "faq")]:
            page.locator(".home-nav-links button", has_text=label).click()
            page.wait_for_timeout(1500)
            top = page.locator(f"#{target} h2").first.bounding_box()["y"]
            check(f"锚点『{label}』标题不被吸顶导航遮挡", top > 70, f"top={top}")

        # ------------------------------------------------------------------
        # 2. Responsive metrics + heading checks + dark scheme
        # ------------------------------------------------------------------
        print("\n== HP-05/HP-06 全断点 ==")
        heights = {}
        for width, height in [(1435, 878), (1200, 878), (1024, 878), (900, 878), (768, 878), (480, 878), (390, 844), (360, 780)]:
            c = browser.new_context(viewport={"width": width, "height": height}, color_scheme="light", locale="zh-CN")
            pg = c.new_page()
            set_mock_routes(pg, ME_UNAUTH)
            pg.goto(BASE, wait_until="networkidle")
            pg.wait_for_timeout(500)
            pg.evaluate("document.fonts.ready")
            metrics = pg.evaluate(
                """() => ({
                  sw: document.documentElement.scrollWidth,
                  iw: window.innerWidth,
                  sh: document.documentElement.scrollHeight,
                  sections: Array.from(document.querySelectorAll('main > section')).map((s) => ({
                    id: s.id || s.className.split(' ').slice(0, 2).join('.'),
                    h: Math.round(s.getBoundingClientRect().height),
                  })),
                })"""
            )
            heights[str(width)] = metrics
            check(f"{width}px 无横向溢出", metrics["sw"] == metrics["iw"], f"scrollWidth={metrics['sw']} innerWidth={metrics['iw']}")
            heading_check(pg, width)
            if width in (1435, 1024, 390):
                pg.screenshot(path=str(OUT / f"after-{width}.png"), full_page=True)
            c.close()
        notes["heights"] = heights
        print("  heights:", {w: m["sh"] for w, m in heights.items()})
        print("  sections 1435:", [(s["id"].split(".")[-1], s["h"]) for s in heights["1435"]["sections"]])
        print("  sections 1024:", [(s["id"].split(".")[-1], s["h"]) for s in heights["1024"]["sections"]])
        print("  sections 390:", [(s["id"].split(".")[-1], s["h"]) for s in heights["390"]["sections"]])

        # HP-04 dark appearance emulation
        print("\n== HP-04 color-scheme ==")
        c = browser.new_context(viewport={"width": 1435, "height": 878}, color_scheme="dark", locale="zh-CN")
        pg = c.new_page()
        set_mock_routes(pg, ME_UNAUTH)
        pg.goto(BASE, wait_until="networkidle")
        pg.wait_for_timeout(500)
        dark = pg.evaluate(
            """() => {
              const home = document.querySelector('.home-page');
              const body = getComputedStyle(document.body);
              const root = getComputedStyle(document.documentElement);
              return {
                rootScheme: root.colorScheme,
                bodyScheme: body.colorScheme,
                homeScheme: getComputedStyle(home).colorScheme,
                homeBg: getComputedStyle(home).backgroundColor,
                homeColor: getComputedStyle(home).color,
                meta: document.querySelector('meta[name="color-scheme"]')?.content,
                bodyBg: body.backgroundColor,
                bodyColor: body.color,
              };
            }"""
        )
        notes["dark"] = dark
        check("深色系统外观下 html/body 声明 light only", dark["rootScheme"] == "light only" and dark["bodyScheme"] == "light only", json.dumps(dark, ensure_ascii=False))
        check("深色系统外观下首页保持浅色纸底", dark["homeBg"] == "rgb(246, 244, 239)" and dark["homeColor"] == "rgb(23, 24, 26)", json.dumps(dark, ensure_ascii=False))
        check("dark 模拟下 meta color-scheme=light only", dark["meta"] == "light only")
        pg.screenshot(path=str(OUT / "after-dark-scheme-1435.png"))
        pg.locator(".home-nav-actions button", has_text="登录").click()
        pg.wait_for_timeout(500)
        login_metrics = pg.evaluate(
            """() => {
              const page = document.querySelector('.auth-page');
              return {
                url: location.pathname,
                scheme: page ? getComputedStyle(page).colorScheme : null,
                bg: page ? getComputedStyle(page).backgroundColor : null,
                bodyBg: getComputedStyle(document.body).backgroundColor,
              };
            }"""
        )
        notes["dark_login"] = login_metrics
        check("深色外观下登录页仍为设计配色（不自动反色）", login_metrics["url"] == "/login" and login_metrics["scheme"] == "light only", json.dumps(login_metrics, ensure_ascii=False))
        pg.screenshot(path=str(OUT / "after-dark-scheme-login.png"))
        c.close()

        ctx.close()
        browser.close()

    json.dump(notes, open(OUT / "after-metrics.json", "w"), ensure_ascii=False, indent=1)

    print("\n================ SUMMARY ================")
    if failures:
        print(f"{len(failures)} FAILURES:")
        for item in failures:
            print(" -", item)
        return 1
    print("ALL PUBLIC CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
