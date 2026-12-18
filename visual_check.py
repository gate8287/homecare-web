#!/usr/bin/env python3
"""index.html을 실제 Chromium(Playwright)으로 열어 화면 동작을 확인하고 스크린샷을 남긴다."""
import pathlib
from playwright.sync_api import sync_playwright

BASE = pathlib.Path(__file__).resolve().parent
OUT = BASE / "preview"
OUT.mkdir(exist_ok=True)
URL = (BASE / "index.html").as_uri()

errors = []

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.goto(URL)
    page.wait_for_timeout(400)

    print("title:", page.title())
    print("hero badge:", page.inner_text("#heroBadge"))
    page.screenshot(path=str(OUT / "01-첫화면.png"), full_page=True)

    # 당진시 빠른 버튼
    page.click("#quickBtns .chipbtn:nth-child(2)")
    page.wait_for_timeout(300)
    print("origin:", page.inner_text("#originLabel"))
    print("summary:", page.inner_text("#summaryStats").replace("\n", " | "))
    cards = page.query_selector_all("#results .center")
    print("cards:", len(cards))
    for c in cards[:5]:
        print("  -", c.inner_text().split("\n")[0], "|", c.inner_text().replace("\n", " ")[:110])
    page.screenshot(path=str(OUT / "02-당진시-TOP5.png"), full_page=True)

    # 10곳 더 보기
    page.click("#moreBtn")
    page.wait_for_timeout(200)
    print("after more:", len(page.query_selector_all("#results .center")), "cards; button:",
          page.inner_text("#moreBtn"))
    page.screenshot(path=str(OUT / "03-당진-10곳.png"), full_page=True)

    # 기관 검색
    page.fill("#query", "대추밭")
    page.wait_for_timeout(400)
    print("search origin:", page.inner_text("#originLabel"))
    print("first card:", page.inner_text("#results .center").replace("\n", " ")[:120])

    # 전화/길찾기 링크 href 확인
    hrefs = page.eval_on_selector_all("#results .center a",
                                      "els => els.slice(0,3).map(e => e.getAttribute('href'))")
    print("links:", hrefs)

    # 여기 기준 버튼 (스크린샷 전에 상태 변화 확인)
    page.click("#results .center [data-origin]")
    page.wait_for_timeout(300)
    print("after '기준점':", page.inner_text("#originLabel"))
    page.screenshot(path=str(OUT / "04-검색-대추밭.png"), full_page=True)

    # 종별 필터
    page.click("#typeChips .chipbtn:nth-child(3)")  # 한의원
    page.wait_for_timeout(250)
    print("한의원 필터 결과:", len(page.query_selector_all("#results .center")))

    # 시도/시군구 선택
    page.select_option("#sidoSel", "전남광주통합특별시")
    page.wait_for_timeout(250)
    page.select_option("#sggSel", "완도군")
    page.wait_for_timeout(250)
    print("완도군 origin:", page.inner_text("#originLabel"))
    page.screenshot(path=str(OUT / "05-전남광주-완도군.png"), full_page=True)

    # 자가진단
    page.click(".tab-btn[data-tab='diag']")
    page.click("#q1 .opt-btn:nth-child(1)")
    page.click("#q2 .opt-btn:nth-child(1)")
    page.click("#q3 .opt-btn:nth-child(1)")
    page.click("#q4 .opt-btn:nth-child(1)")
    page.wait_for_timeout(200)
    print("자가진단:", page.inner_text("#diag-result").replace("\n", " ")[:140])
    page.screenshot(path=str(OUT / "06-자가진단-결과.png"), full_page=True)

    # 전국 현황
    page.click(".tab-btn[data-tab='stats']")
    page.wait_for_timeout(200)
    print("stats:", page.inner_text("#topStats").replace("\n", " | "))
    print("bars:", len(page.query_selector_all("#sidoBars .bar-row")))
    page.screenshot(path=str(OUT / "07-전국현황.png"), full_page=True)

    # 로드맵
    page.click(".tab-btn[data-tab='roadmap']")
    page.wait_for_timeout(200)
    print("roadmap done:", len(page.query_selector_all(".step-row.done")))
    page.screenshot(path=str(OUT / "08-로드맵.png"), full_page=True)

    # 다크 모드
    dark = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                               locale="ko-KR", color_scheme="dark")
    dp = dark.new_page()
    dp.goto(URL)
    dp.click("#quickBtns .chipbtn:nth-child(2)")
    dp.wait_for_timeout(300)
    dp.screenshot(path=str(OUT / "09-다크모드-당진.png"), full_page=True)

    # 데스크톱 폭
    desk = browser.new_context(viewport={"width": 1100, "height": 900}, locale="ko-KR")
    wp = desk.new_page()
    wp.goto(URL)
    wp.select_option("#sidoSel", "충청남도")
    wp.wait_for_timeout(250)
    wp.select_option("#sggSel", "당진시")
    wp.wait_for_timeout(250)
    wp.screenshot(path=str(OUT / "10-데스크톱-당진.png"), full_page=True)

    browser.close()

print("\nerrors:", errors if errors else "none")
print("screenshots:", sorted(p.name for p in OUT.glob("*.png")))
