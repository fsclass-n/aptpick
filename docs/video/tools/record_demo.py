"""Netlify 데모 시연 자동 녹화 (Playwright + Edge). 장면 D01~D16 은 한 세션으로, D17·D18 은 외부 페이지를 사전 로딩 후 따로 녹화.

실행: .venv/Scripts/python docs/video/tools/record_demo.py
결과: docs/video/work/rec/*.webm, work/rec/marks.json (장면별 시작 오프셋, compose.py 가 이 값으로 자른다)
- 앱 내부 이동은 링크 클릭(SPA)으로, /admin 차단 장면만 실제 주소 이동으로 보여 준다
- 강조는 테두리만 0.3초 페이드(화면 전체 딤·플래시 없음), 커서는 클레이색 원형 + 클릭 링
"""
import json
import shutil
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from video_scenes import SCENES  # noqa: E402

BASE = "https://aptpick.netlify.app"
DOCS = "https://aptpick-api.onrender.com/docs"
GH = "https://github.com/fsclass-n/aptpick/blob/main/backend/tests/test_api.py#L155-L172"
WORK = Path(__file__).resolve().parents[1] / "work"
REC = WORK / "rec"
SHOTS = WORK / "shots"
DUR = {s["id"]: s["dur"] for s in SCENES}
CLAY = "#C2653A"

INIT = """
(() => {
  const css = document.createElement('style');
  css.textContent = `main{min-height:100vh}
  #__cur{position:fixed;left:-100px;top:-100px;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:50%;border:3px solid #C2653A;background:rgba(194,101,58,.18);pointer-events:none;z-index:2147483647}
  .__ring{position:fixed;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:50%;border:3px solid #C2653A;pointer-events:none;z-index:2147483646;animation:__r .55s ease-out forwards}
  @keyframes __r{from{transform:scale(.6);opacity:.95}to{transform:scale(2.2);opacity:0}}
  .__hl{position:fixed;border:3px solid #C2653A;border-radius:14px;box-shadow:0 0 0 4px rgba(194,101,58,.18);pointer-events:none;z-index:2147483645;opacity:0;transition:opacity .3s}
  #__url{position:fixed;top:14px;left:50%;transform:translateX(-50%);background:#fff;border:1px solid #E6DFD4;border-radius:999px;padding:10px 26px;font:600 20px 'Malgun Gothic',sans-serif;color:#1A1816;box-shadow:0 6px 24px rgba(0,0,0,.18);z-index:2147483647}`;
  const mount = () => {
    document.documentElement.appendChild(css);
    const c = document.createElement('div'); c.id = '__cur'; document.documentElement.appendChild(c);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
  addEventListener('mousemove', e => { const c = document.getElementById('__cur'); if (c) { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; } }, true);
  addEventListener('mousedown', e => { const r = document.createElement('div'); r.className = '__ring'; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px'; document.documentElement.appendChild(r); setTimeout(() => r.remove(), 600); }, true);
  window.__hl = (el, ms) => {
    const b = el.getBoundingClientRect(); const d = document.createElement('div'); d.className = '__hl';
    d.style.left = (b.left - 6) + 'px'; d.style.top = (b.top - 6) + 'px'; d.style.width = (b.width + 12) + 'px'; d.style.height = (b.height + 12) + 'px';
    document.documentElement.appendChild(d); requestAnimationFrame(() => d.style.opacity = 1);
    setTimeout(() => { d.style.opacity = 0; setTimeout(() => d.remove(), 400); }, ms);
  };
  window.__url = (t) => { let u = document.getElementById('__url'); if (!t) { u && u.remove(); return; } if (!u) { u = document.createElement('div'); u.id = '__url'; document.documentElement.appendChild(u); } u.textContent = t; };
})();
"""


class Rec:
    def __init__(self, page):
        self.p = page
        self.t0 = time.monotonic()
        self.marks = {}
        self.cur = (960, 540)
        self.start = 0.0

    def now(self):
        return time.monotonic() - self.t0

    def mark(self, sid):
        self.marks[sid] = round(self.now(), 2)
        self.start = self.now()
        print("scene", sid, self.marks[sid])

    def fill(self, sid, extra=0.0):
        left = DUR[sid] + extra - (self.now() - self.start)
        if left > 0:
            self.p.wait_for_timeout(int(left * 1000))

    def wait(self, s):
        self.p.wait_for_timeout(int(s * 1000))

    def move_to(self, x, y, sec=0.7):
        n = max(8, int(sec / 0.016))
        x0, y0 = self.cur
        for i in range(1, n + 1):
            t = i / n
            e = t * t * (3 - 2 * t)
            self.p.mouse.move(x0 + (x - x0) * e, y0 + (y - y0) * e)
            self.p.wait_for_timeout(16)
        self.cur = (x, y)

    def box(self, loc):
        loc.first.scroll_into_view_if_needed()
        self.wait(0.15)
        b = loc.first.bounding_box()
        return b

    def point(self, loc, fx=0.5, fy=0.5, sec=0.7):
        b = self.box(loc)
        self.move_to(b["x"] + b["width"] * fx, b["y"] + b["height"] * fy, sec)
        return b

    def click(self, loc, sec=0.7, hold=0.8):
        self.point(loc, sec=sec)
        self.wait(hold)
        loc.first.click()

    def hl(self, loc, sec=2.5):
        loc.first.scroll_into_view_if_needed()
        loc.first.evaluate("(el, ms) => window.__hl(el, ms)", int(sec * 1000))

    def rest(self, x=1500, y=950):
        self.move_to(x, y, 0.6)

    def scroll(self, px, sec=1.6):
        n = max(4, int(sec / 0.03))
        for _ in range(n):
            self.p.mouse.wheel(0, px / n)
            self.p.wait_for_timeout(30)
        self.wait(0.4)


def shot(p, name):
    SHOTS.mkdir(parents=True, exist_ok=True)
    p.screenshot(path=str(SHOTS / f"{name}.png"))


def run_main(pw):
    shutil.rmtree(REC / "main", ignore_errors=True)
    b = pw.chromium.launch(channel="msedge")
    ctx = b.new_context(viewport={"width": 1920, "height": 1080}, record_video_dir=str(REC / "main"), record_video_size={"width": 1920, "height": 1080})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    r = Rec(pg)
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto(BASE, wait_until="networkidle")
    pg.wait_for_timeout(2500)
    r.move_to(960, 540, 0.2)

    r.mark("D01")
    r.rest(960, 300)
    r.point(pg.get_by_text("Netlify 데모").first, 0.5, 0.5, 1.0)
    r.hl(pg.get_by_text("Netlify 데모").first, 4)
    r.wait(4.5)
    r.hl(pg.get_by_text("가상 샘플 데이터 · 실제 시세 아님").first, 4)
    r.point(pg.get_by_text("가상 샘플 데이터 · 실제 시세 아님").first, 0.5, 0.5, 1.2)
    shot(pg, "home")
    r.fill("D01")

    r.mark("D02")
    r.point(pg.locator("main form, main section").first, 0.5, 0.3, 0.8)
    r.wait(2.0)
    r.scroll(1500, 2.4)
    r.hl(pg.get_by_text("어떤 하루를 살고 싶나요?"), 3)
    r.wait(3.2)
    r.hl(pg.locator('a[href="/recommend?persona=family"]').last, 3)
    r.point(pg.locator('a[href="/recommend?persona=family"]').last, 0.5, 0.5, 1.0)
    shot(pg, "persona")
    r.fill("D02")

    r.mark("D03")
    pg.evaluate("window.scrollTo(0,0)")
    r.wait(0.8)
    r.click(pg.locator("header a[href^='/login']").first)
    pg.wait_for_url("**/login**")
    r.wait(1.2)
    shot(pg, "login")
    r.point(pg.get_by_role("button", name="테스트 사용자"), 0.5, 0.5, 0.9)
    r.hl(pg.get_by_role("button", name="테스트 사용자"), 2)
    r.wait(1.6)
    pg.get_by_role("button", name="테스트 사용자").click()
    pg.wait_for_load_state("networkidle")
    r.wait(2.0)
    r.fill("D03")

    r.mark("D04")
    r.point(pg.locator("header nav a", has_text="Life Pick").first, 0.5, 0.5, 0.8)
    r.wait(1.2)
    fam = pg.locator('a[href="/recommend?persona=family"]:visible').first
    r.point(fam, 0.5, 0.5, 0.9)
    r.hl(fam, 2)
    r.wait(1.6)
    fam.click()
    pg.wait_for_url("**persona=family**")
    pg.wait_for_selector("text=추천 이유", timeout=20000)
    r.wait(1.5)
    r.rest(1500, 900)
    shot(pg, "recommend")
    r.hl(pg.get_by_text("내 조건").first, 4)
    r.wait(5.0)
    card = pg.locator('a[href^="/apartments/"]').first
    r.scroll(380, 1.4)
    r.hl(card, 4)
    r.point(card, 0.85, 0.5, 1.0)
    r.fill("D04")

    r.mark("D05")
    r.hl(pg.get_by_text("추천 이유").first, 4)
    r.point(pg.get_by_text("추천 이유").first, 0.9, 0.5, 0.9)
    r.wait(4.5)
    r.hl(pg.get_by_text("주의 사항").first, 4)
    r.point(pg.get_by_text("주의 사항").first, 0.9, 0.5, 0.9)
    r.wait(4.5)
    tag = pg.get_by_text("추천 점수").first
    r.hl(tag, 4)
    r.point(tag, 0.5, 0.5, 0.9)
    shot(pg, "reasons")
    r.fill("D05")

    r.mark("D06")
    link = pg.locator('a[href^="/apartments/"]').first
    r.click(link)
    pg.wait_for_url("**/apartments/**")
    pg.wait_for_selector("text=평형별 시세", timeout=20000)
    r.wait(1.5)
    shot(pg, "detail")
    sec = pg.get_by_text("평형별 시세").first
    r.hl(sec, 5)
    r.point(sec, 0.3, 1.0, 0.9)
    r.wait(6.0)
    r.scroll(720, 2.0)
    r.wait(2.5)
    shot(pg, "detail2")
    r.scroll(520, 1.8)
    r.hl(pg.get_by_text("최근 실거래 내역").first, 3)
    r.point(pg.get_by_text("최근 실거래 내역").first, 0.5, 0.5, 0.9)
    r.fill("D06")

    r.mark("D07")
    pg.evaluate("window.scrollTo(0,0)")
    r.wait(0.8)
    btn = pg.get_by_role("link", name="AI 가격 예측 상세")
    r.click(btn)
    pg.wait_for_url("**/predict/**")
    pg.wait_for_selector("text=예측의 한계", timeout=20000)
    r.wait(2.0)
    shot(pg, "predict")
    r.rest(1500, 900)
    r.scroll(520, 1.6)
    r.hl(pg.get_by_text("예측의 한계").first, 5)
    r.point(pg.get_by_text("예측의 한계").first, 0.5, 0.5, 0.9)
    r.fill("D07")

    r.mark("D08")
    r.click(pg.locator("header nav a[href='/market']").first)
    pg.wait_for_url("**/market")
    pg.wait_for_load_state("networkidle")
    r.wait(2.0)
    shot(pg, "market")
    r.scroll(700, 2.2)
    r.wait(1.0)
    hm = pg.get_by_text("히트맵").first
    r.hl(hm, 4)
    r.point(hm, 0.5, 2.5, 1.0)
    shot(pg, "market2")
    r.fill("D08")

    r.mark("D09")
    pg.go_back()
    pg.wait_for_url("**/predict/**")
    pg.go_back()
    pg.wait_for_url("**/apartments/**")
    pg.wait_for_selector("text=평형별 시세")
    pg.evaluate("window.scrollTo(0,0)")
    r.wait(1.0)
    fav = pg.locator("button:has-text('관심 등록')").first
    r.click(fav)
    r.wait(1.2)
    al = pg.get_by_role("button", name="가격 알림").first
    r.click(al)
    pg.wait_for_selector("text=가격 알림 등록")
    r.wait(0.8)
    inp = pg.locator("input[type=number]").last
    r.point(inp, 0.5, 0.5, 0.8)
    inp.click()
    inp.fill("")
    inp.type("120000", delay=120)
    r.wait(0.8)
    shot(pg, "alert")
    sub = pg.get_by_role("button", name="알림 등록")
    r.click(sub)
    r.wait(1.2)
    bell = pg.locator("header button[aria-label^='알림']").first
    r.click(bell)
    r.wait(1.5)
    shot(pg, "bell")
    r.fill("D09")
    pg.keyboard.press("Escape")

    r.mark("D10")
    r.rest(960, 600)
    pg.evaluate("window.__url('aptpick.netlify.app/admin')")
    r.wait(2.0)
    pg.goto(BASE + "/admin", wait_until="networkidle")
    pg.wait_for_timeout(2500)
    shot(pg, "blocked")
    r.fill("D10")

    r.mark("D11")
    prof = pg.locator("header button:has(svg.lucide-chevron-down)").first
    r.click(prof)
    r.wait(0.8)
    r.click(pg.get_by_role("button", name="로그아웃"))
    pg.wait_for_timeout(1200)
    r.click(pg.locator("header a[href^='/login']").first)
    pg.wait_for_url("**/login**")
    r.wait(0.8)
    tb = pg.get_by_role("button", name="테스트 관리자")
    r.point(tb, 0.5, 0.5, 0.8)
    r.wait(0.8)
    tb.click()
    pg.wait_for_load_state("networkidle")
    r.wait(1.0)
    adm = pg.locator("header a[href='/admin']").first
    r.hl(adm, 3)
    r.click(adm)
    pg.wait_for_url("**/admin")
    r.fill("D11")

    r.mark("D12")
    pg.wait_for_selector("text=읽기 전용", timeout=20000)
    r.wait(1.0)
    shot(pg, "admin")
    r.hl(pg.get_by_text("읽기 전용입니다").first, 4)
    r.point(pg.get_by_text("읽기 전용입니다").first, 0.5, 0.5, 1.0)
    r.wait(5.0)
    r.scroll(480, 1.8)
    r.wait(3.0)
    r.scroll(480, 1.8)
    shot(pg, "admin2")
    r.fill("D12")

    r.mark("D13")
    pg.evaluate("window.scrollTo(0,0)")
    r.click(pg.get_by_role("link", name="데이터 관제"))
    pg.wait_for_url("**/admin/data")
    pg.wait_for_load_state("networkidle")
    r.wait(2.0)
    shot(pg, "admin-data")
    dis = pg.locator("button:disabled").first
    r.hl(dis, 5)
    r.point(dis, 0.5, 0.5, 1.0)
    r.fill("D13")

    r.mark("D14")
    r.click(pg.get_by_role("link", name="AI 모델 관제"))
    pg.wait_for_url("**/admin/models")
    pg.wait_for_load_state("networkidle")
    r.wait(2.0)
    shot(pg, "admin-models")
    r.rest(1500, 800)
    r.scroll(420, 1.6)
    r.fill("D14")

    r.mark("D15")
    r.click(pg.get_by_role("link", name="회원 관리"))
    pg.wait_for_url("**/admin/users")
    pg.wait_for_selector("table")
    r.wait(2.0)
    shot(pg, "admin-users")
    em = pg.locator("table tbody tr td").nth(1)
    r.hl(em, 5)
    r.point(em, 0.5, 0.5, 0.9)
    r.wait(5.5)
    sel = pg.locator("table tbody tr select").first
    r.hl(sel, 6)
    r.point(sel, 0.5, 0.5, 1.0)
    r.fill("D15")

    r.mark("D16")
    r.click(pg.locator("header nav a[href='/reports']").first)
    pg.wait_for_url("**/reports")
    pg.wait_for_selector("a[href^='/reports/']", timeout=20000)
    r.wait(1.5)
    first = pg.locator("a[href^='/reports/']").first
    r.click(first)
    pg.wait_for_url("**/reports/**")
    pg.wait_for_selector("text=본문 수치", timeout=20000)
    r.wait(1.5)
    shot(pg, "report")
    r.hl(pg.get_by_text("규칙 기반").first, 4)
    r.point(pg.get_by_text("규칙 기반").first, 0.5, 0.5, 0.9)
    r.wait(4.0)
    r.hl(pg.get_by_text("본문 수치").first, 4)
    r.point(pg.get_by_text("본문 수치").first, 0.5, 0.5, 0.9)
    r.fill("D16", extra=0.5)
    r.marks["__end"] = round(r.now(), 2)
    print("console errors:", errs[:5])
    ctx.close()
    b.close()
    vids = list((REC / "main").glob("*.webm"))
    shutil.move(vids[0], REC / "main.webm")
    return r.marks


def run_ext(pw, sid, url, setup, hold):
    d = REC / sid
    shutil.rmtree(d, ignore_errors=True)
    b = pw.chromium.launch(channel="msedge")
    ctx = b.new_context(viewport={"width": 1920, "height": 1080}, record_video_dir=str(d), record_video_size={"width": 1920, "height": 1080})
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    r = Rec(pg)
    pg.goto(url, wait_until="networkidle", timeout=90000)
    pg.wait_for_timeout(3000)
    setup(pg, r)
    r.mark(sid)
    hold(pg, r)
    r.fill(sid, extra=0.5)
    shot(pg, sid)
    end = r.now()
    ctx.close()
    b.close()
    shutil.move(list(d.glob("*.webm"))[0], REC / f"{sid}.webm")
    return {sid: r.marks[sid]}


def docs_setup(pg, r):
    r.move_to(1500, 500, 0.3)


def docs_hold(pg, r):
    r.wait(1.5)
    r.scroll(520, 2.0)
    r.wait(2.0)
    r.scroll(520, 2.0)
    r.wait(2.0)
    r.scroll(520, 2.0)


def gh_setup(pg, r):
    r.move_to(1500, 600, 0.3)


def gh_hold(pg, r):
    r.wait(2.0)
    ln = pg.locator("text=test_test_admin_read_only").first
    try:
        r.hl(ln, 6)
        r.point(ln, 0.3, 0.5, 1.2)
    except Exception as e:
        print("gh highlight skipped", e)
    r.wait(6.0)


def main():
    REC.mkdir(parents=True, exist_ok=True)
    marks = {}
    with sync_playwright() as pw:
        marks.update(run_main(pw))
        marks.update(run_ext(pw, "D17", DOCS, docs_setup, docs_hold))
        marks.update(run_ext(pw, "D18", GH, gh_setup, gh_hold))
    (REC / "marks.json").write_text(json.dumps(marks, indent=1), encoding="utf-8")
    print(marks)


if __name__ == "__main__":
    main()
