"""Acceptance checks for round 5: nav scrollspy, hero motion/interactions, register sticky column."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5173/"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = Path("reports/homepage-2026-12-27-motion-nav/verify-output")
OUT.mkdir(parents=True, exist_ok=True)

ME_UNAUTH = {"authenticated": False, "user": None, "csrf_token": None}

failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name} -- {detail}")
        failures.append(f"{name}: {detail}")


NAV_STATE_JS = """() => {
  const ind = document.querySelector('.home-nav-indicator');
  const active = document.querySelector('.home-nav-links button.is-active');
  const ir = ind.getBoundingClientRect();
  const ar = active ? active.getBoundingClientRect() : null;
  return {
    active: active ? active.textContent.trim() : null,
    ariaCurrent: active ? active.getAttribute('aria-current') : null,
    indicator: { x: Math.round(ir.left), w: Math.round(ir.width), opacity: getComputedStyle(ind).opacity },
    activeRect: ar ? { x: Math.round(ar.left), w: Math.round(ar.width) } : null,
    scrollY: Math.round(scrollY),
  };
}"""

NAV_ITEMS_JS = """() => {
  const ind = document.querySelector('.home-nav-indicator');
  const ir = ind.getBoundingClientRect();
  const active = document.querySelector('.home-nav-links button.is-active');
  return {
    active: active ? active.textContent.trim() : null,
    indicator: { left: Math.round(ir.left * 10) / 10, width: Math.round(ir.width * 10) / 10, opacity: Number(getComputedStyle(ind).opacity) },
    items: Array.from(document.querySelectorAll('.home-nav-links button[data-nav]')).map((b) => {
      const r = b.getBoundingClientRect();
      return { label: b.textContent.trim(), left: Math.round(r.left * 10) / 10, width: Math.round(r.width * 10) / 10 };
    }),
    scrollY: Math.round(scrollY),
  };
}"""

SCROLL_GEOM_JS = """() => {
  const y = scrollY;
  const anchor = (id) => document.getElementById(id).getBoundingClientRect().top + y - 156;
  const a0 = anchor('workflow-tour');
  const a1 = anchor('case-walkthrough');
  const span = a1 - a0;
  const band = Math.min(300, Math.max(140, span * 0.5));
  return { start: a1 - band, band, span };
}"""


def nav_aligned(state: dict) -> bool:
    ind, rect = state["indicator"], state["activeRect"]
    return bool(rect) and abs(ind["x"] - rect["x"]) <= 2 and abs(ind["w"] - rect["w"]) <= 2 and ind["opacity"] == "1"


def wait_nav(page, label: str, timeout_ms: int = 4000) -> dict:
    """Wait until the scrollspy has settled on `label` and the pill has finished sliding."""
    deadline = time.time() + timeout_ms / 1000
    state = page.evaluate(NAV_STATE_JS)
    while time.time() < deadline:
        state = page.evaluate(NAV_STATE_JS)
        if state["active"] == label and nav_aligned(state):
            return state
        page.wait_for_timeout(100)
    return state


def mock_me(page) -> None:
    page.route(
        "**/api/auth/me",
        lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(ME_UNAUTH)),
    )


def scroll_to_section(page, section_id: str, offset: int = 84, animate: bool = False) -> None:
    page.evaluate(
        """([id, offset, animate]) => {
          const el = document.getElementById(id);
          const top = el.getBoundingClientRect().top + window.scrollY - offset;
          window.scrollTo({ top, behavior: animate ? 'smooth' : 'instant' });
        }""",
        [section_id, offset, animate],
    )


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 1435, "height": 878}, locale="zh-CN")
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        mock_me(page)
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(2000)

        # ------------------------------------------------------------------
        print("\n== 顶部导航滚动选中态（HP-nav） ==")
        top_state = page.evaluate(NAV_STATE_JS)
        check("页面顶部未选中任何导航项", top_state["active"] is None, json.dumps(top_state, ensure_ascii=False))
        check("顶部指示器隐藏", top_state["indicator"]["opacity"] == "0", json.dumps(top_state["indicator"]))
        indicator_style = page.evaluate(
            """() => { const s = getComputedStyle(document.querySelector('.home-nav-indicator')); return { dur: s.transitionDuration }; }"""
        )
        check("滚动跟手：指示器默认不使用 CSS 过渡", indicator_style["dur"] in ("0s", "0s, 0s, 0s"), json.dumps(indicator_style))

        for section_id, label in [
            ("workflow-tour", "四条线路"),
            ("case-walkthrough", "示例推演"),
            ("lifecycle", "适用阶段"),
            ("boundaries", "隐私与数据"),
            ("faq", "常见疑问"),
        ]:
            scroll_to_section(page, section_id)
            state = wait_nav(page, label)
            check(f"滚到『{label}』时高亮正确", state["active"] == label and state["ariaCurrent"] == "location", json.dumps(state, ensure_ascii=False))
            check(f"『{label}』指示器与文字对齐", nav_aligned(state), json.dumps(state, ensure_ascii=False))

        # --- continuous scroll-linked indicator (no stepwise hops) ---
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(700)
        geom = page.evaluate(SCROLL_GEOM_JS)
        for name, ratio, expected_active in [("前半段", 0.25, "四条线路"), ("后半段", 0.75, "示例推演")]:
            target = round(geom["start"] + geom["band"] * ratio)
            page.evaluate("(t) => window.scrollTo({ top: t, behavior: 'instant' })", target)
            page.wait_for_timeout(55)
            during = page.evaluate(NAV_ITEMS_JS)
            item0, item1 = during["items"][0], during["items"][1]
            check(
                f"滚动过渡{name}：指示器处于两项之间（连续插值）",
                item0["left"] + 4 < during["indicator"]["left"] < item1["left"] - 4,
                json.dumps(during, ensure_ascii=False)[:240],
            )
            check(f"滚动过渡{name}：选中项跟随最近项", during["active"] == expected_active, str(during["active"]))
            wait_nav(page, expected_active, 3000)
            settled = page.evaluate(NAV_ITEMS_JS)
            target_item = next(item for item in settled["items"] if item["label"] == expected_active)
            check(
                f"停稳后指示器吸附到『{expected_active}』",
                settled["active"] == expected_active
                and abs(settled["indicator"]["left"] - target_item["left"]) <= 2
                and abs(settled["indicator"]["width"] - target_item["width"]) <= 2,
                json.dumps(settled, ensure_ascii=False)[:240],
            )
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(600)

        # click-driven smooth scroll + indicator slide
        for label in ["四条线路", "示例推演", "适用阶段", "隐私与数据", "常见疑问"]:
            page.locator(".home-nav-links button", has_text=label).click()
            state = wait_nav(page, label)
            check(f"点击『{label}』后高亮与指示器落位", state["active"] == label and nav_aligned(state), json.dumps(state, ensure_ascii=False))

        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(800)
        check("回到顶部后取消选中", page.evaluate(NAV_STATE_JS)["active"] is None)

        # keyboard activation
        page.locator(".home-nav-links button").nth(1).focus()
        page.keyboard.press("Enter")
        kb_state = wait_nav(page, "示例推演")
        check("键盘 Enter 激活导航项", kb_state["active"] == "示例推演" and nav_aligned(kb_state), json.dumps(kb_state, ensure_ascii=False))

        # --- fast wheel scroll: continuous tracking, no teleport ---
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(700)
        page.mouse.move(700, 500)
        item_lefts = [item["left"] for item in page.evaluate(NAV_ITEMS_JS)["items"]]
        wheel_samples = []
        for _ in range(40):
            page.mouse.wheel(0, 120)
            page.wait_for_timeout(14)
            wheel_samples.append(
                page.evaluate(
                    """() => { const ind = document.querySelector('.home-nav-indicator'); const r = ind.getBoundingClientRect(); return { left: Math.round(r.left * 10) / 10, opacity: Number(getComputedStyle(ind).opacity), active: document.querySelector('.home-nav-links button.is-active')?.textContent.trim() ?? null }; }"""
                )
            )
        intermediate = [s for s in wheel_samples if s["opacity"] > 0.5 and all(abs(s["left"] - l) > 2 for l in item_lefts)]
        distinct_x = len({round(s["left"]) for s in intermediate})
        check("快速滚动时指示器连续跟手（出现多个中间位置）", distinct_x >= 4, f"distinct={distinct_x}")
        order = ["四条线路", "示例推演", "适用阶段", "隐私与数据", "常见疑问"]
        active_sequence = [s["active"] for s in wheel_samples if s["active"]]
        check(
            "快速滚动时选中项按顺序切换",
            bool(active_sequence)
            and active_sequence[0] == "四条线路"
            and active_sequence[-1] == "常见疑问"
            and active_sequence == sorted(active_sequence, key=lambda x: order.index(x)),
            str(active_sequence),
        )
        final_state = wait_nav(page, "常见疑问", 3000)
        check("快速滚动停止后吸附到最后一项", final_state["active"] == "常见疑问" and nav_aligned(final_state), json.dumps(final_state, ensure_ascii=False))
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(900)

        # 1024px still shows the nav and keeps the indicator aligned
        page.set_viewport_size({"width": 1024, "height": 878})
        page.wait_for_timeout(900)
        scroll_to_section(page, "lifecycle")
        state_1024 = wait_nav(page, "适用阶段")
        check("1024px 导航选中与对齐", state_1024["active"] == "适用阶段" and nav_aligned(state_1024), json.dumps(state_1024, ensure_ascii=False))
        page.set_viewport_size({"width": 1435, "height": 878})
        page.wait_for_timeout(800)

        # mobile drawer active state
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(600)
        scroll_to_section(page, "lifecycle", offset=70)
        page.wait_for_timeout(700)
        page.locator(".home-mobile-toggle").click()
        page.wait_for_timeout(350)
        drawer_active = page.locator(".home-mobile-drawer-inner button.is-active")
        check("移动端抽屉高亮当前区块", drawer_active.all_inner_texts() == ["适用阶段"] and drawer_active.first.get_attribute("aria-current") == "location", str(drawer_active.all_inner_texts()))
        page.screenshot(path=str(OUT / "nav-mobile-drawer-active-390.png"))
        page.locator(".home-mobile-drawer-inner button", has_text="常见疑问").click()
        page.wait_for_timeout(1900)
        mobile_state = page.evaluate(
            """() => ({ active: document.querySelector('.home-nav-links button.is-active')?.textContent ?? null, drawer: Boolean(document.querySelector('.home-mobile-drawer')), top: Math.round(document.querySelector('#faq h2').getBoundingClientRect().top) })"""
        )
        check("移动端点击导航后抽屉关闭并滚到目标", mobile_state["active"] == "常见疑问" and not mobile_state["drawer"] and mobile_state["top"] > 70, json.dumps(mobile_state, ensure_ascii=False))
        # resize back -> indicator re-measured
        page.set_viewport_size({"width": 1435, "height": 878})
        page.wait_for_timeout(900)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        scroll_to_section(page, "lifecycle")
        resized_state = wait_nav(page, "适用阶段")
        check("窄屏切回桌面后指示器重新对齐", resized_state["active"] == "适用阶段" and nav_aligned(resized_state), json.dumps(resized_state, ensure_ascii=False))

        # ------------------------------------------------------------------
        print("\n== Hero 动效与交互 ==")
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(1600)
        hero = page.evaluate(
            """() => {
              const q = (s) => document.querySelector(s);
              const cs = (s, ps) => getComputedStyle(q(s), ps || null);
              const h1 = q('.home-hero-copy h1');
              const mark = q('.home-hero-mark');
              return {
                h1Text: h1.innerText.replace(/\\n/g, ' '),
                markText: mark.innerText,
                markColor: cs('.home-hero-mark').color,
                underline: cs('.home-hero-mark', '::after').width,
                underlineTransform: cs('.home-hero-mark', '::after').transform,
                h1Anim: cs('.home-hero-copy h1 > span').animationName,
                dossierAnim: cs('.home-hero-dossier-wrap').animationName,
                sealAnim: cs('.home-dossier-seal').animationName,
                meterAnim: cs('.home-dossier-meter-track').animationName,
                ambientAnim: cs('.home-hero', '::before').animationName,
                h1Opacity: cs('.home-hero-copy h1 > span').opacity,
                dossierOpacity: cs('.home-hero-dossier-wrap').opacity,
                sheetOpacity: cs('.home-dossier-sheet').opacity,
                heroH: Math.round(q('.home-hero').getBoundingClientRect().height),
                sheetH: Math.round(q('.home-dossier-sheet').getBoundingClientRect().height),
                meterLabel: q('.home-dossier-meter').getAttribute('aria-label'),
                meterWidths: Array.from(q('.home-dossier-meter-track').children).map((el) => Math.round(el.getBoundingClientRect().width)),
                trackWidth: Math.round(q('.home-dossier-meter-track').getBoundingClientRect().width),
                hintDisplay: cs('.home-dossier-hint').display,
              };
            }"""
        )
        check("Hero h1 文案不变", hero["h1Text"] == "签约先看清条款， 退租算清每一笔押金。", hero["h1Text"])
        check("押金采用朱砂强调", hero["markText"] == "押金" and hero["markColor"] == "rgb(194, 58, 48)", json.dumps(hero, ensure_ascii=False)[:180])
        check("押金金色下划线已绘制", float(hero["underline"].replace("px", "")) > 50 and hero["underlineTransform"] in ("none", "matrix(1, 0, 0, 1, 0, 0)"), str(hero["underline"]))
        check("入场动效已配置", hero["h1Anim"] == "home-rise" and hero["dossierAnim"] == "home-dossier-in" and hero["sealAnim"] == "home-seal-in", json.dumps({k: hero[k] for k in ["h1Anim", "dossierAnim", "sealAnim"]}))
        check("押金去向条与氛围动画已配置", hero["meterAnim"] == "home-meter-draw" and hero["ambientAnim"] == "home-ambient-drift", json.dumps({k: hero[k] for k in ["meterAnim", "ambientAnim"]}))
        check("动画结束后内容完全可见", hero["h1Opacity"] == "1" and hero["dossierOpacity"] == "1" and hero["sheetOpacity"] == "1", json.dumps(hero, ensure_ascii=False)[:180])
        check("押金去向条比例约为 18% / 82% / 3%", abs(hero["meterWidths"][0] / hero["trackWidth"] - 0.18) < 0.02 and abs(hero["meterWidths"][1] / hero["trackWidth"] - 0.82) < 0.02 and abs(hero["meterWidths"][2] / hero["trackWidth"] - 0.03) < 0.02, str(hero["meterWidths"]) + "/" + str(hero["trackWidth"]))
        check("押金去向条有完整屏幕阅读器说明", "计入参考扣减 ¥1,800" in hero["meterLabel"] and "参考返还 ¥8,200 至 ¥10,000" in hero["meterLabel"], hero["meterLabel"])

        # route hover preview
        expected_previews = [
            "高风险 · 第五条：主体结构与自然损耗维修责任全部转嫁",
            "玄关、客厅、卧室、厨房、卫生间、阳台六区已归档",
            "合同押金 ¥10,000 − 计入参考扣减 ¥1,800 = 参考下限 ¥8,200",
            "12315 / 人民调解 / 小额诉讼三通道，正文与自查附页分开导出",
        ]
        routes = page.locator(".home-dossier-route")
        for index, expected in enumerate(expected_previews):
            routes.nth(index).hover()
            page.wait_for_timeout(260)
            preview = page.locator(".home-dossier-preview").inner_text()
            check(f"悬停线路 {index + 1} 更新案卷预览", preview == expected, preview)
            sheet_h = page.locator(".home-dossier-sheet").bounding_box()["height"]
            check(f"悬停线路 {index + 1} 不引起案卷高度跳动", abs(sheet_h - hero["sheetH"]) <= 1, f"{sheet_h} vs {hero['sheetH']}")
        page.locator(".home-hero-copy h1").hover()
        page.wait_for_timeout(260)
        check("移出后恢复默认预览", page.locator(".home-dossier-preview").inner_text() == "合同条款、入住照片与退租押金主张在同一案卷中互证")
        routes.nth(2).focus()
        page.wait_for_timeout(260)
        check("键盘聚焦线路也更新预览", page.locator(".home-dossier-preview").inner_text() == expected_previews[2])
        page.locator(".home-hero-copy h1").hover()
        page.wait_for_timeout(200)

        # claim hover -> meter highlight
        claims = page.locator(".home-dossier-claim")
        wrapper = page.locator(".home-hero-dossier-wrap")
        claims.nth(0).hover()
        page.wait_for_timeout(240)
        wall_claim = wrapper.get_attribute("data-claim")
        wall_highlight = page.evaluate(
            """() => { const d = document.querySelector('.home-dossier-meter-deduct'); const l = document.querySelector('.home-dossier-meter-legend .is-deduct'); return { shadow: getComputedStyle(d).boxShadow, legend: getComputedStyle(l).fontWeight }; }"""
        )
        check("悬停墙面扣款高亮计入扣减段", wall_claim == "wall" and wall_highlight["shadow"] != "none", f"{wall_claim} / {wall_highlight}")
        page.screenshot(path=str(OUT / "hero-claim-wall-hover-1435.png"))
        claims.nth(1).hover()
        page.wait_for_timeout(240)
        curtain_claim = wrapper.get_attribute("data-claim")
        curtain_highlight = page.evaluate(
            """() => { const e = document.querySelector('.home-dossier-meter-excluded'); const l = document.querySelector('.home-dossier-meter-legend .is-excluded'); return { border: getComputedStyle(e).borderColor, legend: getComputedStyle(l).fontWeight }; }"""
        )
        check("悬停窗帘扣款高亮未计入标记", curtain_claim == "curtain" and curtain_highlight["legend"] == "700", f"{curtain_claim} / {curtain_highlight}")
        page.screenshot(path=str(OUT / "hero-claim-curtain-hover-1435.png"))

        # pointer tilt + spotlight
        box = wrapper.bounding_box()
        page.mouse.move(box["x"] + box["width"] * 0.8, box["y"] + box["height"] * 0.3)
        page.wait_for_timeout(400)
        tilt = page.evaluate(
            """() => { const e = document.querySelector('.home-hero-dossier-wrap'); const s = getComputedStyle(document.querySelector('.home-dossier-sheet')); return { x: e.style.getPropertyValue('--tilt-x'), y: e.style.getPropertyValue('--tilt-y'), gx: e.style.getPropertyValue('--glow-x'), transform: s.transform }; }"""
        )
        check("鼠标在案卷上移动触发 3D 倾斜与聚光", float(tilt["x"] or 0) > 0.1 and tilt["transform"] != "none" and tilt["gx"] != "", json.dumps(tilt, ensure_ascii=False))
        page.screenshot(path=str(OUT / "hero-tilt-1435.png"))
        page.mouse.move(20, 20)
        page.wait_for_timeout(400)
        reset = page.evaluate("""() => { const e = document.querySelector('.home-hero-dossier-wrap'); return { x: e.style.getPropertyValue('--tilt-x'), y: e.style.getPropertyValue('--tilt-y') }; }""")
        check("鼠标离开后倾斜复位", reset["x"] == "0" and reset["y"] == "0", json.dumps(reset))

        # route click -> tour deposit tab
        page.locator(".home-dossier-route").nth(2).click()
        page.wait_for_timeout(1900)
        after_route = page.evaluate(
            """() => ({ y: Math.round(scrollY), active: document.querySelector('.home-nav-links button.is-active')?.textContent ?? null, tab: document.querySelector('.home-tour-tab.is-active')?.innerText.replace(/\\n/g, ' | ') ?? null })"""
        )
        check("点击案卷『03 押金核算』打开对应线路", after_route["tab"] and "押金核算" in after_route["tab"] and after_route["y"] > 600 and after_route["active"] == "四条线路", json.dumps(after_route, ensure_ascii=False))

        # claim click -> walkthrough (and clears highlight state)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(700)
        claims.nth(0).click()
        page.wait_for_timeout(1900)
        after_claim = page.evaluate(
            """() => ({ y: Math.round(scrollY), active: document.querySelector('.home-nav-links button.is-active')?.textContent ?? null, claim: document.querySelector('.home-hero-dossier-wrap')?.getAttribute('data-claim') ?? null })"""
        )
        check("点击扣款卡进入示例推演并清除高亮", after_claim["active"] == "示例推演" and after_claim["y"] > 1500 and after_claim["claim"] in (None, ""), json.dumps(after_claim, ensure_ascii=False))

        check("Hero 交互过程无 pageerror", not errors, str(errors[:2]))
        page.screenshot(path=str(OUT / "hero-final-1435.png"))

        # ------------------------------------------------------------------
        print("\n== 减弱动效偏好 ==")
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(600)
        rm = page.evaluate(
            """() => {
              const q = (s) => document.querySelector(s);
              const cs = (s, ps) => getComputedStyle(q(s), ps || null);
              return {
                h1Anim: cs('.home-hero-copy h1 > span').animationDuration,
                dossierAnim: cs('.home-hero-dossier-wrap').animationDuration,
                ambientAnim: cs('.home-hero', '::before').animationDuration,
                markAnim: cs('.home-hero-mark', '::after').animationDuration,
                indicatorTransition: cs('.home-nav-indicator').transitionDuration,
                h1Opacity: cs('.home-hero-copy h1 > span').opacity,
                dossierOpacity: cs('.home-hero-dossier-wrap').opacity,
                markWidth: cs('.home-hero-mark', '::after').width,
              };
            }"""
        )
        check("减弱动效下入场/氛围/下划线动画被压缩", rm["h1Anim"] == "1e-05s" and rm["dossierAnim"] == "1e-05s" and rm["ambientAnim"] == "1e-05s" and rm["markAnim"] == "1e-05s", json.dumps(rm))
        check("减弱动效下指示器过渡关闭", rm["indicatorTransition"] in ("0s", "0s, 0s, 0s", "1e-05s"), json.dumps(rm))
        check("减弱动效下内容直接可见", rm["h1Opacity"] == "1" and rm["dossierOpacity"] == "1" and float(rm["markWidth"].replace("px", "")) > 50, json.dumps(rm))
        box = wrapper.bounding_box()
        page.mouse.move(box["x"] + box["width"] * 0.7, box["y"] + box["height"] * 0.35)
        page.wait_for_timeout(300)
        tilt_rm = page.evaluate("""() => { const e = document.querySelector('.home-hero-dossier-wrap'); return { x: e.style.getPropertyValue('--tilt-x'), y: e.style.getPropertyValue('--tilt-y') }; }""")
        check("减弱动效下不启用指针倾斜", tilt_rm["x"] in ("", "0") and tilt_rm["y"] in ("", "0"), json.dumps(tilt_rm))
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        geom_rm = page.evaluate(SCROLL_GEOM_JS)
        page.evaluate("(t) => window.scrollTo({ top: t, behavior: 'instant' })", round(geom_rm["start"] + geom_rm["band"] * 0.25))
        page.wait_for_timeout(70)
        rm_mid = page.evaluate(NAV_ITEMS_JS)
        rm_first = rm_mid["items"][0]
        check(
            "减弱动效下指示器不做连续滑动（直接落到选中项）",
            abs(rm_mid["indicator"]["left"] - rm_first["left"]) <= 2 and rm_mid["active"] == "四条线路",
            json.dumps(rm_mid, ensure_ascii=False)[:220],
        )
        page.locator(".home-nav-links button", has_text="适用阶段").click()
        rm_state = wait_nav(page, "适用阶段", 2500)
        check("减弱动效下导航仍能跳到目标区块", rm_state["active"] == "适用阶段" and nav_aligned(rm_state), json.dumps(rm_state, ensure_ascii=False))
        page.emulate_media(reduced_motion="no-preference")
        page.screenshot(path=str(OUT / "reduced-motion-hero-1435.png"))
        ctx.close()

        # ------------------------------------------------------------------
        print("\n== 注册页左栏固定（用户反馈） ==")
        for width, height in [(1435, 760), (1435, 878)]:
            c = browser.new_context(viewport={"width": width, "height": height}, locale="zh-CN")
            pg = c.new_page()
            mock_me(pg)
            pg.goto(BASE + "register", wait_until="networkidle")
            pg.wait_for_timeout(800)

            def measure() -> dict:
                return pg.evaluate(
                    """() => {
                      const q = (s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return { top: Math.round(r.top), h: Math.round(r.height), bottom: Math.round(r.bottom) }; };
                      return { y: Math.round(scrollY), docH: document.documentElement.scrollHeight, brand: q('.auth-story-top'), copy: q('.auth-story-copy'), cover: q('.auth-cover-sheet'), seal: q('.cover-seal'), card: q('.auth-card'), inner: q('.auth-story-inner'), story: q('.auth-story'), innerPos: getComputedStyle(document.querySelector('.auth-story-inner')).position };
                    }"""
                )

            before = measure()
            pg.locator(".auth-consent-check .ui-check-box").click()
            pg.wait_for_timeout(500)
            after = measure()
            detail = json.dumps({"before": before, "after": after}, ensure_ascii=False)
            check(f"{width}x{height} 勾选协议后左栏品牌位置不移动", abs(after["brand"]["top"] - before["brand"]["top"]) <= 1, detail[:260])
            check(f"{width}x{height} 勾选协议后左栏标题不移动", abs(after["copy"]["top"] - before["copy"]["top"]) <= 1, detail[:260])
            check(f"{width}x{height} 勾选协议后左栏案卷封面不移动", abs(after["cover"]["top"] - before["cover"]["top"]) <= 1, detail[:260])
            check(f"{width}x{height} 勾选协议后右栏确实变高", after["card"]["h"] - before["card"]["h"] >= 50, f"{before['card']['h']} -> {after['card']['h']}")
            check(f"{width}x{height} 桌面左栏使用 sticky 内层", before["innerPos"] == "sticky", before["innerPos"])
            if height == 760:
                pg.screenshot(path=str(OUT / "register-after-consent-760.png"))
                pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
                pg.wait_for_timeout(500)
                scrolled = measure()
                scroll_detail = json.dumps(scrolled, ensure_ascii=False)
                check("760 滚动到表单底部时左栏仍固定", abs(scrolled["copy"]["top"] - before["copy"]["top"]) <= 1 and abs(scrolled["cover"]["top"] - before["cover"]["top"]) <= 1 and scrolled["inner"]["top"] == 0, scroll_detail[:300])
                pg.screenshot(path=str(OUT / "register-scrolled-760.png"))
                # reset and capture "before" view too
                pg.evaluate("window.scrollTo(0, 0)")
                pg.wait_for_timeout(300)
                pg.screenshot(path=str(OUT / "register-after-consent-top-760.png"))
            c.close()

        # mobile register
        c = browser.new_context(viewport={"width": 390, "height": 844}, locale="zh-CN")
        pg = c.new_page()
        mock_me(pg)
        pg.goto(BASE + "register", wait_until="networkidle")
        pg.wait_for_timeout(700)
        pg.locator(".auth-consent-check .ui-check-box").click()
        pg.wait_for_timeout(400)
        mob = pg.evaluate(
            """() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, innerPos: getComputedStyle(document.querySelector('.auth-story-inner')).position, innerH: Math.round(document.querySelector('.auth-story-inner').getBoundingClientRect().height), cover: getComputedStyle(document.querySelector('.auth-cover-sheet')).display, docH: document.documentElement.scrollHeight })"""
        )
        check("移动端注册页布局正常（无横向溢出、封面隐藏）", mob["sw"] == mob["iw"] and mob["innerPos"] == "relative" and mob["cover"] == "none", json.dumps(mob, ensure_ascii=False))
        pg.screenshot(path=str(OUT / "register-390.png"), full_page=True)
        c.close()

        browser.close()

    print("\n================ SUMMARY ================")
    if failures:
        print(f"{len(failures)} FAILURES:")
        for item in failures:
            print(" -", item)
        return 1
    print("ALL INTERACTION CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
