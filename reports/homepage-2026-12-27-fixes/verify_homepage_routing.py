"""Routing/CTA acceptance checks for HP-02 (cases list + authority deep link)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5173/"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = Path("reports/homepage-2026-12-27-fixes/verify-output")
OUT.mkdir(parents=True, exist_ok=True)

USER = {
    "id": "11111111-1111-1111-1111-111111111111",
    "phone": "13912345678",
    "username": None,
    "display_name": "林试用",
    "role": "tenant",
    "role_label": "租客",
    "status": "active",
}
AUTH = {"authenticated": True, "user": USER, "csrf_token": "csrf-test"}
UNAUTH = {"authenticated": False, "user": None, "csrf_token": None}

CASES = [
    {
        "id": "case-aaa",
        "title": "张江一居室 · 2026 退租",
        "state": {"demo": True, "address": "上海市浦东新区张江路 100 弄 2 号 301 室"},
        "revision": 3,
        "access": "owner",
        "created_at": "2026-12-20T10:00:00+08:00",
        "updated_at": "2026-12-27T10:00:00+08:00",
    },
    {
        "id": "case-bbb",
        "title": "第三轮空状态检查",
        "state": {"address": "上海市徐汇区漕溪路 9 弄 1 号 502 室"},
        "revision": 1,
        "access": "owner",
        "created_at": "2026-12-21T10:00:00+08:00",
        "updated_at": "2026-12-26T10:00:00+08:00",
    },
]

failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name} -- {detail}")
        failures.append(f"{name}: {detail}")


def mock_api(page, payload: dict, cases: list) -> None:
    # Catch-all first; later registrations take precedence in Playwright.
    page.route(
        "**/api/**",
        lambda r: r.fulfill(status=404, content_type="application/json", body='{"detail":"mock"}'),
    )
    page.route(
        "**/api/auth/me",
        lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(payload)),
    )
    page.route(
        "**/api/cases",
        lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(cases)),
    )
    page.route("**/api/audit", lambda r: r.fulfill(status=200, content_type="application/json", body="[]"))
    page.route("**/api/v1/counselors", lambda r: r.fulfill(status=200, content_type="application/json", body="[]"))
    page.route(
        re.compile(r".*/api/v1/cases/[^/]+/access$"),
        lambda r: r.fulfill(status=200, content_type="application/json", body="[]"),
    )


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])

        # ------------------------------------------------------------------
        # Logged-out CTAs
        # ------------------------------------------------------------------
        print("\n== 未登录 CTA ==")
        ctx = browser.new_context(viewport={"width": 1435, "height": 878}, locale="zh-CN")
        page = ctx.new_page()
        mock_api(page, UNAUTH, [])
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(500)
        hero_buttons = page.locator(".home-hero-cta > .button")
        check("未登录 Hero 两按钮", hero_buttons.all_inner_texts() == ["新建我的租赁案件", "登录工作台"], str(hero_buttons.all_inner_texts()))
        hero_buttons.nth(0).click()
        page.wait_for_timeout(300)
        check("『新建我的租赁案件』→ /register", page.url.endswith("/register"), page.url)
        check("注册页 title", page.title() == "注册 · 租安 LeaseGuard", page.title())
        page.locator(".auth-back-home").click()
        page.wait_for_timeout(300)
        check("注册页返回首页", page.url.rstrip("/") == BASE.rstrip("/"), page.url)
        page.locator(".home-hero-cta > .button").nth(1).click()
        page.wait_for_timeout(300)
        check("『登录工作台』→ /login", page.url.endswith("/login"), page.url)
        page.locator(".auth-back-home").click()
        page.wait_for_timeout(300)
        page.locator(".home-sovereignty-bar .button").click()
        page.wait_for_timeout(300)
        check("边界区未登录 CTA → /register", page.url.endswith("/register"), page.url)
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(300)
        page.locator(".home-closing-actions .button").nth(0).click()
        page.wait_for_timeout(300)
        check("收尾 CTA 未登录 → /register", page.url.endswith("/register"), page.url)
        ctx.close()

        # ------------------------------------------------------------------
        # Logged-in CTAs: primary vs secondary vs authority
        # ------------------------------------------------------------------
        print("\n== 已登录 CTA 落点 ==")
        ctx = browser.new_context(viewport={"width": 1435, "height": 878}, locale="zh-CN")
        page = ctx.new_page()
        mock_api(page, AUTH, CASES)
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(600)
        check("已登录导航按钮", "进入工作台（林试用）" in page.locator(".home-nav-actions").inner_text(), page.locator(".home-nav-actions").inner_text())
        logged_hero = page.locator(".home-hero-cta > .button")
        check("已登录 Hero 两按钮不同动作", logged_hero.all_inner_texts() == ["进入我的工作台", "查看案件列表"], str(logged_hero.all_inner_texts()))

        # primary -> default workspace (case overview)
        logged_hero.nth(0).click()
        page.wait_for_timeout(1400)
        primary_url = page.url
        check("『进入我的工作台』落到案件总览", bool(re.search(r"/cases/[^/]+/overview$", primary_url)), primary_url)
        check("『进入我的工作台』title", "案件总览" in page.title(), page.title())
        page.screenshot(path=str(OUT / "after-primary-overview.png"))

        # secondary -> cases list
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(500)
        page.locator(".home-hero-cta > .button").nth(1).click()
        page.wait_for_timeout(1400)
        secondary_url = page.url
        check("『查看案件列表』落到 /cases", secondary_url.rstrip("/").endswith("/cases"), secondary_url)
        check("主/次 CTA 落点不同", primary_url != secondary_url, f"{primary_url} vs {secondary_url}")
        check("案件列表 title", page.title() == "案件列表 · 租安 LeaseGuard", page.title())
        h1s = page.locator("main h1").all_inner_texts()
        check("案件列表页有 h1『案件列表』", h1s == ["案件列表"], str(h1s))
        page.wait_for_timeout(500)
        list_text = page.locator("main.content").inner_text()
        check("案件列表展示两个案件", "张江一居室 · 2026 退租" in list_text and "第三轮空状态检查" in list_text, list_text[:200])
        check("案件列表展示地址与更新时间", "张江路" in list_text and "2026" in list_text, list_text[:240])
        check("案件列表有『进入案件』按钮", page.get_by_role("button", name="进入案件").count() >= 2, str(page.get_by_role("button", name="进入案件").count()))
        check("案件列表有新建案件入口", page.get_by_role("button", name=re.compile("新建案件")).count() >= 1)
        page.screenshot(path=str(OUT / "after-case-list.png"), full_page=True)

        # click a case from list
        page.get_by_role("button", name="进入案件").nth(1).click()
        page.wait_for_timeout(1200)
        check("从列表进入案件 → 对应案件总览", page.url.endswith("/cases/case-bbb/overview"), page.url)
        check("进入案件后 title 正确", "案件总览" in page.title() and "第三轮空状态检查" in page.title(), page.title())

        # browser back returns to list
        page.go_back()
        page.wait_for_timeout(900)
        check("浏览器后退回到案件列表", page.url.rstrip("/").endswith("/cases") and page.locator("main h1").inner_text() == "案件列表", f"{page.url} / {page.locator('main h1').all_inner_texts()}")
        check("后退后 title 为案件列表", page.title() == "案件列表 · 租安 LeaseGuard", page.title())

        # sidebar "全部案件" -> list; sidebar nav -> exits list mode
        page.get_by_role("button", name="进入案件").nth(0).click()
        page.wait_for_timeout(1000)
        check("选择第一个案件 → case-aaa", page.url.endswith("/cases/case-aaa/overview"), page.url)
        page.locator(".case-history-all").click()
        page.wait_for_timeout(700)
        check("侧边栏『全部案件』进入列表", page.url.rstrip("/").endswith("/cases") and page.locator("main h1").inner_text() == "案件列表", page.url)
        page.locator(".side-nav .nav-item", has_text="合同审查").click()
        page.wait_for_timeout(800)
        check("列表页点侧边导航回到案件线路", re.search(r"/cases/case-aaa/review$", page.url) is not None, page.url)
        check("回到线路后标题正确", "合同审查" in page.title(), page.title())

        # authority deep link from home
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(500)
        authority_btn = page.locator(".home-sovereignty-bar .button")
        check("边界区按钮文案", authority_btn.inner_text().strip() == "进入授权与数据", authority_btn.inner_text())
        authority_btn.click()
        page.wait_for_timeout(1600)
        check("『进入授权与数据』落到授权页", bool(re.search(r"/cases/[^/]+/authority$", page.url)), page.url)
        check("授权页 title", "授权与数据" in page.title(), page.title())
        auth_h1 = page.locator("main h1").all_inner_texts()
        check("授权页 h1 为『授权与数据』", auth_h1 == ["授权与数据"], str(auth_h1))
        page.screenshot(path=str(OUT / "after-authority.png"), full_page=True)

        # closing CTA secondary -> case list
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(400)
        closing = page.locator(".home-closing-actions .button")
        check("收尾 CTA 已登录两按钮", closing.all_inner_texts() == ["回到工作台", "查看案件列表"], str(closing.all_inner_texts()))
        closing.nth(1).click()
        page.wait_for_timeout(1200)
        check("收尾『查看案件列表』→ /cases", page.url.rstrip("/").endswith("/cases") and page.locator("main h1").inner_text() == "案件列表", page.url)

        # footer "查看案件列表"
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(400)
        page.locator(".home-footer-links button", has_text="查看案件列表").click()
        page.wait_for_timeout(1000)
        check("页脚『查看案件列表』→ /cases", page.url.rstrip("/").endswith("/cases") and page.locator("main h1").inner_text() == "案件列表", page.url)
        ctx.close()

        # ------------------------------------------------------------------
        # Empty cases list
        # ------------------------------------------------------------------
        print("\n== 空案件列表 ==")
        ctx = browser.new_context(viewport={"width": 1435, "height": 878}, locale="zh-CN")
        page = ctx.new_page()
        mock_api(page, AUTH, [])
        page.goto(BASE + "cases", wait_until="networkidle")
        page.wait_for_timeout(900)
        check("空列表 URL 保持 /cases", page.url.rstrip("/").endswith("/cases"), page.url)
        empty_text = page.locator("main.content").inner_text()
        check("空列表展示空状态与新建入口", "还没有租赁案件" in empty_text and "新建案件" in empty_text, empty_text[:200])
        page.get_by_role("button", name="新建案件").first.click()
        page.wait_for_timeout(300)
        check("空列表可打开新建案件弹窗", page.locator(".modal").count() > 0 or page.get_by_text("案件名称（必填）").count() > 0)
        page.screenshot(path=str(OUT / "after-case-list-empty.png"))
        ctx.close()

        browser.close()

    print("\n================ SUMMARY ================")
    if failures:
        print(f"{len(failures)} FAILURES:")
        for item in failures:
            print(" -", item)
        return 1
    print("ALL ROUTING CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
