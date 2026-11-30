"""aptpick 프로젝트 발표자료 생성 (python-pptx)

사용: .venv/Scripts/python scripts/make_aptpick_deck.py  →  docs/프로젝트_발표자료.pptx
- 디자인: Living Editorial (서비스 UI 팔레트와 동일), 16:9, 안전 여백 0.8in
- 폰트: 어느 PC 에서나 레이아웃이 유지되도록 Malgun Gothic 지정 (SUIT/Pretendard 설치 PC 는 FONT 만 바꾸면 됨)
- 모든 텍스트 프레임: 마진 0 · word_wrap · auto_size NONE, 단락 간격은 space_after 로 제어
- 높이 추정(est_height)으로 넘침 가능성을 생성 시 경고
"""
from io import BytesIO
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from PIL import Image
import segno

OUT = Path(__file__).resolve().parents[1] / "docs" / "프로젝트_발표자료.pptx"
ASSETS = Path(__file__).resolve().parents[1] / "docs" / "deck_assets"
FONT = "Malgun Gothic"
TOTAL = 16

INK, INKSUB, IVORY, CARD, LINE = "1A1816", "35312E", "F8F5F0", "FFFFFF", "E6DFD4"
CLAY, CLAYD, CLAYL, SAGE = "C2653A", "A9522C", "E1A47F", "6A8F5D"
UP, DOWN, FLAT, PICK, WARN, WARNS = "D92D4A", "2F62D8", "78716C", "3F7A4F", "B25B07", "FDF5E6"
SUB, PLACE, DKLINE = "78716C", "F3EFE9", "2E2926"

WARNINGS: list[str] = []
_cur = {"n": 0}


# ------------------------------------------------------------------ 기본 도구
def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h)


def R(text, bold=None, color=None, size=None):
    return (text, {"bold": bold, "color": color, "size": size})


def P(*runs, size=None, after=None, align=None, color=None, bold=None):
    return {"runs": [r if isinstance(r, tuple) else R(r) for r in runs], "size": size, "after": after, "align": align,
            "color": color, "bold": bold}


def est_lines(text: str, w_in: float, pt: float, bold=False) -> int:
    cap = w_in * 72 * 0.93
    total = 0
    for para in text.split("\n"):
        width, n = 0.0, 1
        for ch in para:
            cw = pt * (1.0 if ord(ch) > 0x2E80 else 0.3 if ch == " " else 0.6)
            cw *= 1.05 if bold else 1.0
            if width + cw > cap:
                n, width = n + 1, cw
            else:
                width += cw
        total += n
    return total


def est_height(paras, w_in, size, line=1.2, after=6) -> float:
    h = 0.0
    for p in paras:
        text = "".join(r[0] for r in p["runs"])
        sz = p["size"] or size
        bold = bool(p["bold"]) or any(r[1].get("bold") for r in p["runs"])
        h += est_lines(text, w_in, sz, bold) * sz * line * 1.2 / 72 + (p["after"] if p["after"] is not None else after) / 72
    return h


def new_slide(prs, dark=False):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(INK if dark else IVORY)
    _cur["n"] += 1
    return s


def rect(s, x, y, w, h, fill=CARD, line=LINE, lw=1.0, shape=MSO_SHAPE.RECTANGLE, radius=None, dash=False):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    if fill:
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(fill)
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = rgb(line)
        sh.line.width = Pt(lw)
        if dash:
            sh.line.dash_style = MSO_LINE.DASH
    else:
        sh.line.fill.background()
    return sh


def text(s, x, y, w, h, paras, size=12.5, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line=1.2,
         after=6, shape=None, check=True):
    """텍스트 박스 (마진 0). paras: str | P(...) 목록. shape 가 주어지면 해당 도형의 텍스트 프레임 사용."""
    if isinstance(paras, (str, dict)):
        paras = [paras]
    paras = [P(p) if isinstance(p, str) else p for p in paras]
    tb = shape if shape is not None else s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = p["align"] or align
        para.line_spacing = line
        para.space_after = Pt(p["after"] if p["after"] is not None else after)
        para.space_before = Pt(0)
        for t, st in p["runs"]:
            r = para.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(st["size"] or p["size"] or size)
            f.bold = st["bold"] if st["bold"] is not None else (p["bold"] if p["bold"] is not None else bold)
            f.color.rgb = rgb(st["color"] or p["color"] or color)
    if check:
        need = est_height(paras, w, size, line, after)
        if need > h + 0.02:
            WARNINGS.append(f"slide {_cur['n']}: 텍스트 넘침 가능 (필요 {need:.2f}in > {h:.2f}in) — {''.join(r[0] for r in paras[0]['runs'])[:28]}")
    return tb


def chip(s, label, x, y, w=None, h=0.3, fill=CLAY, color="FFFFFF", size=11, bold=True, line=None):
    if w is None:
        w = sum(size * (1.0 if ord(c) > 0x2E80 else 0.62) for c in label) / 72 + 0.32
    sh = rect(s, x, y, w, h, fill=fill, line=line, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(s, x, y, w, h, P(label, align=PP_ALIGN.CENTER), size=size, color=color, bold=bold, anchor=MSO_ANCHOR.MIDDLE, shape=sh, check=False, after=0)
    return w


def pin(s, n, x, y, d=0.38, fill=CLAY, color="FFFFFF"):
    sh = rect(s, x, y, d, d, fill=fill, line=None, shape=MSO_SHAPE.OVAL)
    text(s, x, y, d, d, P(str(n), align=PP_ALIGN.CENTER), size=12, color=color, bold=True, anchor=MSO_ANCHOR.MIDDLE, shape=sh, check=False, after=0)


def card(s, x, y, w, h, fill=CARD, line=LINE, dash=False, radius=0.05):
    return rect(s, x, y, w, h, fill=fill, line=line, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=radius, dash=dash)


def arrow(s, x1, y1, x2, y2, color=SUB, w=1.5):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(w)
    ln = c.line._get_or_add_ln()
    etree.SubElement(ln, qn("a:tailEnd")).set("type", "triangle")


def bullets(s, x, y, w, h, items, tsize=14, bsize=12.5, dark=False, gap=9):
    """items: (제목, 설명) — 제목 Bold, 설명 Sub. 불릿 마커는 Clay 점."""
    paras = []
    for t, b in items:
        paras.append(P(R("● ", color=CLAY, size=tsize - 4), R(t, bold=True, color="FFFFFF" if dark else INK), size=tsize, after=2))
        if b:
            paras.append(P(R(b, color="D8D2C9" if dark else SUB), size=bsize, after=gap))
    return text(s, x, y, w, h, paras, size=bsize, after=gap)


def header(s, no, cat, title, sub=None):
    chip(s, cat, 12.53 - (sum(11 * (1.0 if ord(c) > 0x2E80 else 0.62) for c in cat) / 72 + 0.32), 0.42, fill=CLAY)
    text(s, 0.8, 0.8, 11.73, 0.6, P(R(f"{no:02d}  ", color=CLAY), R(title)), size=28, bold=True, anchor=MSO_ANCHOR.MIDDLE, check=False)
    if sub:
        text(s, 0.8, 1.42, 11.73, 0.35, sub, size=13, color=SUB)


def skyline(s, x0=3.3, base=7.22, color=LINE):
    hs = [0.2, 0.36, 0.28, 0.5, 0.32, 0.24, 0.44, 0.3, 0.18]
    x = x0
    for h in hs:
        rect(s, x, base - h, 0.4, h, fill=None, line=color, lw=1.0)
        x += 0.52


def footer(s, no, dark=False, sample=False):
    skyline(s, color=DKLINE if dark else LINE)
    fg = "FFFFFF" if dark else INK
    text(s, 0.8, 6.98, 2.0, 0.3, P(R("aptpick", color=fg), R(".", color=CLAY)), size=12, bold=True, check=False, after=0)
    text(s, 11.0, 6.98, 1.53, 0.3, P(f"{no:02d} / {TOTAL}", align=PP_ALIGN.RIGHT), size=11, color="D8D2C9" if dark else SUB, check=False, after=0)
    if sample:
        chip(s, "가상 샘플 데이터 기준", 10.18, 6.66, 2.35, 0.26, fill=WARNS, color=WARN, size=10, line=WARN)


def placeholder(s, x, y, w, h, caption, dark=False):
    rect(s, x, y, w, h, fill="2A2623" if dark else PLACE, line="6B635C" if dark else "C9BFB0", lw=1.25, dash=True)
    text(s, x, y, w, h, P(caption, align=PP_ALIGN.CENTER), size=11.5, color="B9B1A7" if dark else SUB, anchor=MSO_ANCHOR.MIDDLE, check=False, after=0)


def picture(s, x, y, w, h, name, focus=0.0):
    """docs/deck_assets 캡처를 (w x h) 비율로 잘라 넣는다. focus: 세로 자르기 기준(0=위, 1=아래)"""
    im = Image.open(ASSETS / name).convert("RGB")
    iw, ih = im.size
    if iw / ih > w / h:
        nw = int(ih * w / h); l = (iw - nw) // 2; im = im.crop((l, 0, l + nw, ih))
    else:
        nh = int(iw * h / w); t = int((ih - nh) * focus); im = im.crop((0, t, iw, t + nh))
    buf = BytesIO(); im.save(buf, "JPEG", quality=90); buf.seek(0)
    pic = s.shapes.add_picture(buf, Inches(x), Inches(y), Inches(w), Inches(h))
    pic.line.color.rgb = rgb(LINE); pic.line.width = Pt(1)


def qr(s, x, y, size, url):
    """흰 타일 위에 URL QR 코드를 넣는다 (어두운 배경에서도 인식되도록 여백 포함)"""
    rect(s, x, y, size, size, fill="FFFFFF", line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    buf = BytesIO(); segno.make(url, error="m").save(buf, kind="png", scale=12, border=0, dark="#1A1816"); buf.seek(0)
    pad = size * 0.09
    s.shapes.add_picture(buf, Inches(x + pad), Inches(y + pad), Inches(size - 2 * pad), Inches(size - 2 * pad))


def blueprint_grid(s):
    for i in range(0, 28):
        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(i * 0.5), 0, Inches(i * 0.5), Inches(7.5))
        c.line.color.rgb = rgb(DKLINE)
        c.line.width = Pt(0.5)
        c.line.dash_style = MSO_LINE.SQUARE_DOT
    for j in range(0, 16):
        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, Inches(j * 0.5), Inches(13.333), Inches(j * 0.5))
        c.line.color.rgb = rgb(DKLINE)
        c.line.width = Pt(0.5)
        c.line.dash_style = MSO_LINE.SQUARE_DOT


def logo(s, x, y, size=0.62, light=True):
    rect(s, x, y, size, size, fill=IVORY if light else INK, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.28)
    k = size / 64
    tri = s.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(x + 12 * k), Inches(y + 16 * k), Inches(40 * k), Inches(16 * k))
    tri.fill.solid(); tri.fill.fore_color.rgb = rgb(INK if light else IVORY); tri.line.fill.background(); tri.shadow.inherit = False
    body = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 16 * k), Inches(y + 31 * k), Inches(32 * k), Inches(16 * k))
    body.fill.solid(); body.fill.fore_color.rgb = rgb(INK if light else IVORY); body.line.fill.background(); body.shadow.inherit = False
    rect(s, x + 41 * k, y + 11 * k, 12 * k, 12 * k, fill=CLAY, line=None, shape=MSO_SHAPE.OVAL)


def grid_table(s, x, y, cols, header_row, rows, row_h=0.55, head_h=0.4, size=11.5, hl=None, aligns=None):
    aligns = aligns or [PP_ALIGN.LEFT] * len(cols)
    rect(s, x, y, sum(cols), head_h, fill=INK, line=None)
    cx = x
    for hi, (c, t) in enumerate(zip(cols, header_row)):
        text(s, cx + 0.12, y, c - 0.24, head_h, P(t, align=aligns[hi]), size=size, color="FFFFFF", bold=True, anchor=MSO_ANCHOR.MIDDLE, check=False, after=0)
        cx += c
    yy = y + head_h
    for ri, row in enumerate(rows):
        rect(s, x, yy, sum(cols), row_h, fill="FBEFE7" if hl == ri else CARD, line=LINE)
        cx = x
        for ci, (c, t) in enumerate(zip(cols, row)):
            bold = (ci == 0) or (hl == ri)
            text(s, cx + 0.12, yy, c - 0.24, row_h, P(t, align=aligns[ci]), size=size, color=CLAYD if hl == ri and ci == 0 else INK, bold=bold,
                 anchor=MSO_ANCHOR.MIDDLE, line=1.15, after=0)
            cx += c
        yy += row_h
    return yy


def notes(s, body: str):
    s.notes_slide.notes_text_frame.text = body.strip()


CX, CW = 0.8, 11.73  # 콘텐츠 좌측·폭
TOP = 1.95


# ------------------------------------------------------------------ 슬라이드
def s01(prs):
    s = new_slide(prs, dark=True)
    blueprint_grid(s)
    logo(s, 0.8, 0.8, 0.7)
    text(s, 1.65, 0.82, 4, 0.66, P(R("aptpick", color="FFFFFF"), R(".", color=CLAY)), size=30, bold=True, anchor=MSO_ANCHOR.MIDDLE, check=False)
    text(s, 0.8, 1.95, 9.2, 1.75, [P("데이터로 분석하고,", after=0), P(R("AI로 찾는", color=CLAYL), R(" 나에게 맞는 부동산", color="FFFFFF"))],
         size=40, color="FFFFFF", bold=True, line=1.15)
    chip(s, "공공 실거래 데이터 × AI 맞춤 추천 플랫폼", 0.8, 3.9, fill=CLAY, size=12, h=0.34)
    text(s, 0.8, 4.4, 9.2, 0.3, "프로젝트 발표 · 발표자 박미금 (조장 · PM · Frontend · UI/UX)", size=13, color="D8D2C9")
    team = [("박미금", "조장 · PM\nFrontend · UI/UX", True), ("김모란", "AI 모델링\nMachine Learning", False),
            ("이오리", "데이터 분석·수집\nAI 리포트·산출물", False), ("홍기흥", "Backend · TiDB\nInfra · CI/CD", False)]
    x = 0.8
    for name, role, me in team:
        card(s, x, 4.95, 2.8, 1.15, fill=CLAYD if me else INKSUB, line=CLAY if me else "4A4541")
        text(s, x + 0.2, 5.08, 2.4, 0.35, P(R(name, bold=True), R("  발표" if me else "", size=11, color="FBE3D5")), size=17, color="FFFFFF", check=False)
        text(s, x + 0.2, 5.5, 2.4, 0.5, role, size=11.5, color="F1E7DE" if me else "D8D2C9", line=1.15)
        x += 2.977
    text(s, 0.8, 6.3, 9.3, 0.5, "aptpick.netlify.app · aptpick.onrender.com · aptpick-api.onrender.com/docs\ngithub.com/fsclass-n/aptpick", size=11, color="B9B1A7", line=1.2, after=0)
    qr(s, 10.2, 0.8, 2.33, "https://fsclass-n.github.io/aptpick/")
    text(s, 10.2, 3.25, 2.33, 0.5, "포트폴리오 · 영상 · 온라인 발표", size=11, color="B9B1A7", align=PP_ALIGN.CENTER, check=False)
    footer(s, 1, dark=True)
    notes(s, """
안녕하세요, 발표를 맡은 박미금입니다. 저희 4명은 공공 부동산 데이터와 AI를 결합한 아파트 분석·추천 플랫폼 aptpick을 만들었어요.
저는 조장으로 PM과 프런트엔드를 맡았고, 김모란 님은 AI 모델링, 이오리 님은 데이터 수집·분석과 AI 리포트, 홍기흥 님은 백엔드와 인프라를 맡았어요.
오늘은 기능 소개보다 '왜 그렇게 설계했는지'와 '문제를 어떻게 측정하고 고쳤는지'를 중심으로 20분 동안 말씀드릴게요.
한 가지 먼저 솔직하게 밝히면, 아직 공공데이터 인증키를 적용하기 전이라 화면에 보이는 숫자는 가상 샘플 데이터 기준이에요. 그래서 모든 화면에 '가상 샘플 데이터'라고 표시해 두었고, 발표 중에도 샘플 기준 수치는 그렇게 짚고 넘어갈게요.""")


def s02(prs):
    s = new_slide(prs)
    header(s, 2, "WHY", "흩어진 가격, 근거 없는 정보, 동떨어진 매물",
           "부동산 정보를 볼 때 마주하는 세 가지 불편에서 출발했어요")
    items = [("가격이 뒤섞여 있다", "실거래가(계약된 가격)·호가(희망 가격)·추정가가 한 화면에 섞여 어떤 숫자를 믿어야 할지 알기 어려워요.", ["실거래가", "호가", "추정가"]),
             ("근거 없는 '오른다'", "출처와 기준일 없는 시세 전망, 상승률만 앞세운 순위는 의사결정 근거가 되기 어려워요.", ["출처 없음", "기준일 없음"]),
             ("내 삶과 동떨어진 검색", "출퇴근·학군·반려동물 같은 생활 조건이 필터에 반영되지 않아 결국 일일이 발품을 팔게 돼요.", ["교통", "학군", "생활 인프라"])]
    x = CX
    for i, (t, b, tags) in enumerate(items, 1):
        card(s, x, TOP, 3.77, 3.05)
        pin(s, i, x + 0.25, TOP + 0.25)
        text(s, x + 0.25, TOP + 0.8, 3.27, 0.4, t, size=15.5, bold=True)
        text(s, x + 0.25, TOP + 1.3, 3.27, 1.1, b, size=12.5, color=SUB, line=1.25)
        cx = x + 0.25
        for tg in tags:
            cx += chip(s, tg, cx, TOP + 2.5, fill=PLACE, color=INKSUB, size=10.5, h=0.28, line=LINE) + 0.08
        x += 3.98
    rect(s, CX, 5.25, CW, 1.3, fill=INK, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.07)
    chip(s, "aptpick 의 답", 1.1, 5.45, fill=CLAY, size=11)
    text(s, 1.1, 5.85, 11.1, 0.35, "3단 가격 구분  ·  모든 숫자에 출처와 기준일  ·  라이프스타일 조건 기반 추천", size=16, color="FFFFFF", bold=True)
    text(s, 1.1, 6.22, 11.1, 0.28, "데이터가 없으면 만들지 않는다 — 허위 실거래가·통계 생성 금지, 샘플은 샘플이라고 표시", size=12, color="D8D2C9")
    footer(s, 2)
    notes(s, """
이 프로젝트는 세 가지 불편에서 시작했어요.
첫째, 부동산 정보에는 실거래가, 호가, 추정가가 한 화면에 섞여 있어요. 실거래가는 실제로 계약된 가격이고 호가는 판매자가 부르는 희망 가격인데, 구분이 흐릿하면 숫자를 믿기 어려워요.
둘째, 출처와 기준일이 없는 '오른다, 내린다' 같은 정보가 많아요. 상승률만 보고 순위를 매기면 근거가 약하죠.
셋째, 출퇴근이나 학군, 반려동물 같은 내 생활 조건이 검색 필터에 잘 안 들어가서 결국 발품을 팔게 돼요.
그래서 저희의 답은 세 가지예요. 가격을 세 단계로 구분하고, 모든 숫자에 출처와 기준일을 붙이고, 생활 조건 기반으로 추천하는 거예요. 그리고 데이터가 없으면 숫자를 만들어내지 않는다는 원칙을 처음부터 세웠어요.""")


def s03(prs):
    s = new_slide(prs)
    header(s, 3, "WHAT", "검색에서 추천까지, 모든 숫자에 출처를", "4단계 여정과 3단 가격 구분이 서비스의 뼈대예요")
    steps = [("Search", "통합 검색·지도", "지역·가격·면적·준공연도 필터와 지도 가격 마커, 생활 인프라 표시"),
             ("Analyze", "시장 분석", "변동률, 거래량, 전세가율, 변동성과 상승·하락 히트맵"),
             ("Estimate", "AI 적정가", "적정가·예측 범위·신뢰도, 기준일·모델 버전·한계 표기"),
             ("Pick", "맞춤 추천", "예산·지역·교통·학군·목적 반영 점수와 추천 이유·주의 사항")]
    w, gap, x = 2.7075, 0.3, CX
    for i, (en, ko, desc) in enumerate(steps, 1):
        card(s, x, TOP, w, 2.6)
        pin(s, i, x + 0.22, TOP + 0.22)
        text(s, x + 0.75, TOP + 0.2, w - 0.9, 0.42, en, size=18, bold=True, color=CLAY, anchor=MSO_ANCHOR.MIDDLE, check=False)
        text(s, x + 0.22, TOP + 0.85, w - 0.44, 0.35, ko, size=15, bold=True)
        text(s, x + 0.22, TOP + 1.3, w - 0.44, 1.2, desc, size=12, color=SUB, line=1.25)
        if i < 4:
            arrow(s, x + w + 0.03, TOP + 1.3, x + w + gap - 0.03, TOP + 1.3, color=CLAY, w=2)
        x += w + gap
    tiers = [("실거래가", "실제 계약된 가격 · 국토교통부 신고 기준 · 해제 거래 제외", INK, "FFFFFF"),
             ("호가", "판매자·중개업체가 등록한 희망 가격 (등록 매물)", PLACE, INK),
             ("AI 추정가", "모델의 통계적 추정치 · 기준일·모델 버전·범위·한계 함께 표기", "FBEFE7", CLAYD)]
    x = CX
    for label, desc, fill, fg in tiers:
        card(s, x, 4.8, 3.77, 1.1, fill=fill, line=LINE)
        chip(s, label, x + 0.22, 4.98, fill=CLAY if fill == INK else (INK if fill == PLACE else CLAY), size=11)
        text(s, x + 0.22, 5.38, 3.33, 0.5, desc, size=11.5, color="D8D2C9" if fill == INK else SUB, line=1.2)
        x += 3.98
    text(s, CX, 6.1, CW, 0.3, "※ 모든 화면에 데이터 기준일·출처를 표시하고, 샘플 데이터에는 '가상 샘플 데이터 · 실제 시세 아님' 배지를 붙여요.", size=12, color=SUB)
    footer(s, 3)
    notes(s, """
서비스는 Search, Analyze, Estimate, Pick 네 단계로 이어져요. 검색하고, 시장을 분석하고, AI로 적정가를 추정하고, 마지막에 나에게 맞는 매물을 고르는 흐름이에요.
그리고 이 모든 단계를 관통하는 장치가 아래의 3단 가격 구분이에요. 실거래가는 국토교통부에 신고된 실제 계약 가격이고, 해제된 거래는 통계에서 제외해요. 호가는 중개업체나 판매자가 등록한 희망 가격이고, AI 추정가는 모델이 낸 통계적 추정치예요.
같은 카드 안에서도 이 세 가지를 라벨로 분명하게 나눠 보여줘요. 또 모든 화면에 데이터 기준일과 출처를 표시하고, 샘플 데이터면 '가상 샘플 데이터' 배지를 붙여서 실제 시세로 오해하지 않게 했어요.""")


def s04(prs):
    s = new_slide(prs)
    header(s, 4, "ARCHITECTURE", "한 번 빌드, 세 곳으로 나뉘는 배포 구조")
    box = lambda x, y, w, h, t1, t2, fill=CARD, fg=INK, sub=SUB, dash=False, line=LINE: (card(s, x, y, w, h, fill=fill, dash=dash, line=line), text(
        s, x + 0.15, y + 0.12, w - 0.3, h - 0.2, [P(t1, size=13.5, bold=True, color=fg, after=3), P(t2, size=11, color=sub, after=0)], size=11, line=1.2))
    box(0.8, 3.2, 1.75, 1.5, "사용자\n브라우저", "React 19 SPA\nVite 8 · Tailwind v4", fill=INK, fg="FFFFFF", sub="D8D2C9", line=INK)
    box(3.05, 1.95, 3.0, 1.2, "Netlify 데모", "VITE_USE_MOCK=true\n브라우저 Mock · 가상 샘플")
    box(3.05, 3.3, 3.0, 1.2, "Render Static (운영)", "VITE_API_BASE_URL → API\nbuildFilter: frontend/**")
    box(3.05, 4.65, 3.0, 1.2, "AWS EC2 · Nginx (구성 예정)", "HTTPS · DuckDNS\n스크립트·워크플로 준비", dash=True, line="B9B1A7")
    box(6.55, 2.85, 2.85, 2.05, "FastAPI (Render Docker)", "76 endpoints · Swagger\nJWT · WebSocket\nRate Limit · CORS", fill="FBEFE7", line=CLAY)
    box(9.9, 1.95, 2.63, 1.35, "TiDB Cloud `aptpick`", "24 tables · TLS\nSQLite 자동 대체")
    box(9.9, 3.6, 2.63, 2.25, "외부 연동", "국토교통부 OpenAPI\nKakao Local · Map\nGoogle Gemini\nOAuth Google·Naver·Kakao")
    for ty in (2.55, 3.9, 5.25):
        arrow(s, 2.58, 3.95, 3.02, ty)
    arrow(s, 6.08, 3.9, 6.52, 3.75)
    arrow(s, 6.08, 5.25, 6.52, 4.4)
    arrow(s, 9.43, 3.3, 9.87, 2.7)
    arrow(s, 9.43, 4.4, 9.87, 4.6)
    text(s, 0.8, 6.05, 11.7, 0.55, "Netlify 는 백엔드 없이 시연하는 Mock 데모, 운영 프런트는 Render, 통합 운영은 AWS(예정). 운영 API 는 TiDB 연결을 확인했어요.",
         size=12, color=SUB, line=1.2)
    footer(s, 4)
    notes(s, """
전체 구조는 이렇게 생겼어요. 사용자는 React 단일 페이지 앱을 쓰고, 이 프런트엔드가 세 곳에 배포돼요.
첫 번째는 Netlify 데모예요. 여기는 백엔드 없이 브라우저 안의 Mock 데이터로 동작해서, 서버가 꺼져 있어도 시연할 수 있어요. 두 번째는 Render의 정적 사이트로 이게 운영 프런트고, 실제 API와 통신해요. 세 번째는 AWS EC2에 Nginx와 HTTPS를 올리는 통합 운영 환경인데, 이건 스크립트와 워크플로까지 준비했고 서버 구성은 아직 예정이에요.
API는 Render에서 Docker로 도는 FastAPI이고, 홍기흥 님이 설계했어요. 엔드포인트가 76개고 Swagger 문서가 자동으로 만들어져요. 데이터베이스는 TiDB Cloud에 aptpick이라는 이름으로 두고, 설정이 없으면 로컬에서는 SQLite로 자동으로 대체돼요. 운영 API가 TiDB에 연결된 것도 직접 확인했어요.""")


def s05(prs):
    s = new_slide(prs)
    header(s, 5, "TECH STACK & WHY", "왜 이 스택을 선택했나", "대안과 비교한 선택 이유 — 팀 규모와 무료 배포 환경이 기준이었어요")
    cols = [1.75, 2.55, 2.0, 5.43]
    rows = [["백엔드", "FastAPI", "Spring Boot", "타입 힌트 기반 검증·Swagger 자동 문서, ML 코드와 같은 Python 이라 모델을 그대로 서비스에 연결"],
            ["데이터베이스", "TiDB Cloud (MySQL 호환)", "AWS RDS", "무료 서버리스 플랜, SQLAlchemy 로 로컬 SQLite 와 같은 코드 사용 (TLS 검증)"],
            ["ML 모델", "HistGradientBoosting", "XGBoost · LightGBM", "추가 의존성 없이 결측 처리, Render 무료 메모리에 적합. 비교 스크립트로 타 모델도 검증"],
            ["지도", "Leaflet + OSM (기본)", "Kakao Maps 단독", "API 키 없이 데모 가능, 엔진 추상화로 키 설정 시 Kakao 로 교체"]]
    end = grid_table(s, CX, TOP, cols, ["영역", "선택", "대안", "선택 이유"], rows, row_h=0.88, head_h=0.42, size=12)
    text(s, CX, end + 0.28, 2.2, 0.3, "그 밖의 구성", size=13, bold=True, check=False)
    x = CX + 1.6
    for t in ["React 19", "Vite 8", "Tailwind v4", "TanStack Query", "Recharts", "SQLAlchemy 2.0", "Docker"]:
        x += chip(s, t, x, end + 0.24, fill=PLACE, color=INKSUB, size=10.5, h=0.3, line=LINE) + 0.1
    footer(s, 5)
    notes(s, """
기술 선택은 '팀 규모가 작고 무료 환경에서 운영한다'는 조건이 기준이었어요.
백엔드는 FastAPI를 골랐어요. 타입 힌트로 입력 검증이 되고 Swagger 문서가 자동으로 나오고, 무엇보다 김모란 님의 ML 코드가 같은 Python이라서 모델을 서비스에 바로 연결할 수 있었어요.
데이터베이스는 TiDB Cloud예요. 무료 서버리스 플랜이 있고 MySQL과 호환돼서, SQLAlchemy 덕분에 로컬 SQLite와 같은 코드를 쓸 수 있어요.
모델은 scikit-learn의 HistGradientBoosting을 운영에 썼어요. 추가 의존성 없이 결측값을 처리하고, Render 무료 메모리에서도 돌아가요. 그렇다고 다른 모델을 무시한 건 아니고, 비교 스크립트로 Ridge와 랜덤포레스트도 같은 조건에서 비교했어요.
지도는 Leaflet과 OpenStreetMap을 기본으로 했어요. API 키 없이도 데모가 되고, 키를 설정하면 카카오맵으로 엔진을 바꿀 수 있게 추상화해 두었어요.""")


def s06(prs):
    s = new_slide(prs)
    header(s, 6, "CORE TECH ① DATA", "공공 실거래를 믿을 수 있게 적재하기", "국토교통부 매매·전월세 수집기 — 구현·모킹 테스트 완료, 인증키 발급 후 실데이터 적재(로드맵)")
    steps = [("OpenAPI 호출", "LAWD_CD 5자리\nDEAL_YMD 6자리"), ("응답 검증", "resultCode 확인\n3회 지수 백오프"), ("정규화", "만원 · ㎡\n법정동 5자리"),
             ("중복 제거", "sha1 source_key\nUNIQUE"), ("TiDB 적재", "해제 거래 표시\n수집 이력 기록"), ("통계 재계산", "지역 통계·AI 재학습\nWebSocket 알림")]
    w, gap, x = 1.78, 0.21, CX
    for i, (t, d) in enumerate(steps, 1):
        card(s, x, TOP, w, 1.55)
        pin(s, i, x + 0.15, TOP + 0.15, d=0.32)
        text(s, x + 0.15, TOP + 0.58, w - 0.3, 0.3, t, size=13, bold=True, check=False)
        text(s, x + 0.15, TOP + 0.92, w - 0.3, 0.55, d, size=11, color=SUB, line=1.2, after=0)
        if i < 6:
            arrow(s, x + w + 0.01, TOP + 0.78, x + w + gap - 0.01, TOP + 0.78, color=CLAY, w=1.75)
        x += w + gap
    card(s, CX, 3.8, 5.75, 2.75)
    text(s, CX + 0.25, 3.98, 5.3, 0.35, "신뢰성 장치", size=15, bold=True, color=CLAYD, check=False)
    bullets(s, CX + 0.25, 4.4, 5.3, 2.1, [("스키마 검증 — 필수 필드 누락 행은 invalid 로 집계·제외", ""), ("멱등 적재 — 재수집 시 duplicates 로 집계, 중복 INSERT 없음", ""),
                                          ("해제(취소) 거래 — canceled 표시, 통계에서 제외", ""), ("수집 이력 — data_collection_logs 에 건수·오류 기록", "")], tsize=12.5, bsize=11, gap=7)
    card(s, 6.78, 3.8, 5.75, 2.75, fill=INK, line=INK)
    text(s, 7.03, 3.98, 5.3, 0.35, "실거래 ≠ 호가, 테이블부터 분리", size=15, bold=True, color=CLAYL, check=False)
    text(s, 7.03, 4.45, 5.3, 2.0, [P(R("transaction_history · rental_history", bold=True, color="FFFFFF"), after=2), P("국토교통부 실거래 (계약 완료 가격)", color="D8D2C9", size=11.5, after=10),
                                    P(R("properties", bold=True, color="FFFFFF"), after=2), P("중개업체·판매자 등록 매물 (호가)", color="D8D2C9", size=11.5, after=10),
                                    P(R("source = sample | molit", bold=True, color="FFFFFF"), after=2), P("샘플과 실데이터를 컬럼으로 분리, 관리자에서 샘플 일괄 삭제", color="D8D2C9", size=11.5, after=0)], size=12.5)
    footer(s, 6)
    notes(s, """
데이터 파이프라인은 이오리 님과 홍기흥 님이 함께 설계했어요. 핵심은 '믿을 수 있게 적재하는 것'이에요.
국토교통부 OpenAPI를 지역코드와 계약년월로 호출하면, 먼저 응답 코드를 검증하고 실패하면 지수 백오프로 세 번까지 재시도해요. 그다음 금액은 만원, 면적은 제곱미터, 지역은 법정동 다섯 자리로 정규화해요.
중복 제거는 거래 정보를 합친 sha1 키를 UNIQUE로 걸어서 해결했어요. 같은 달을 다시 수집해도 중복으로 쌓이지 않아서 멱등하게 돌려도 안전해요. 해제된 거래는 표시만 해두고 통계에서는 뺐고, 수집할 때마다 건수와 오류를 이력 테이블에 남겨요.
그리고 실거래와 호가는 테이블부터 나눴어요. 또 source 컬럼으로 샘플과 실데이터를 구분해서, 나중에 실데이터로 바꿀 때 샘플만 깔끔하게 지울 수 있어요.
정직하게 말씀드리면, 이 수집기는 가짜 응답을 이용한 테스트까지 통과했지만 인증키를 받기 전이라 실데이터 적재는 로드맵이에요.""")


def s07(prs):
    s = new_slide(prs)
    header(s, 7, "CORE TECH ② ML", "누수를 막은 AI 적정가 추정", "김모란 님이 설계 · 시간 기준 holdout (최근 3개월 333건 검증, 학습 3,590건)")
    bullets(s, CX, TOP, 6.5, 4.6, [
        ("타깃 log(㎡당가)", "면적 규모 차이를 정규화한 뒤 전용면적을 곱해 가격으로 환산"),
        ("누수 차단 — 지역 시세지수", "현재 월을 제외한 직전 3개월 평균만 사용해 정답 정보 유입을 막음"),
        ("단지 프리미엄 인코딩", "지역지수 대비 잔차를 평활(m=8) 타깃 인코딩 — 소표본 과적합 완화"),
        ("피처 15개", "면적·층·경과연수·세대수·좌표·역/학교 거리·인프라 수 등. 중요도 1위는 지역 시세지수"),
        ("예측 구간 보정", "분위수 회귀(10·90%) + 분할 등각 배율 ×1.5 — 80% 포함률 67.6% → 81.1%")], tsize=14, bsize=12, gap=8)
    card(s, 7.7, TOP, 4.83, 1.55, fill=INK, line=INK)
    text(s, 7.95, TOP + 0.15, 2.4, 0.9, P("3.26%", size=48, bold=True, color="FFFFFF", after=0), anchor=MSO_ANCHOR.MIDDLE, check=False)
    text(s, 10.05, TOP + 0.3, 2.35, 1.1, [P("MAPE (운영 모델)", size=12, color=CLAYL, bold=True, after=2), P("R² 0.993 · MAE 4,264만\nRMSE 7,545만", size=11.5, color="D8D2C9", after=0)], size=11.5, line=1.2)
    cols = [2.35, 0.8, 0.88, 0.8]
    rows = [["HGB (운영)", "3.26%", "4,264", "0.993"], ["RandomForest", "3.53%", "4,739", "0.992"], ["Ridge", "3.87%", "4,886", "0.992"], ["기준선*", "4.44%", "5,125", "0.992"]]
    end = grid_table(s, 7.7, 3.7, [2.0, 0.85, 1.05, 0.93], ["모델", "MAPE", "MAE(만)", "R²"], rows, row_h=0.46, head_h=0.4, size=11.5, hl=0,
                     aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT])
    text(s, 7.7, end + 0.1, 4.83, 0.6, "*기준선 = 지역지수 + 단지 프리미엄. 샘플은 생성 규칙이 단순해 R² 가 높게 나와요 — 실데이터에서 재평가 필요.", size=10.5, color=SUB, line=1.2)
    footer(s, 7, sample=True)
    notes(s, """
AI 적정가 모델은 김모란 님이 설계했어요. 샘플 데이터 기준 수치라는 점을 먼저 말씀드릴게요.
타깃은 제곱미터당 가격의 로그값이에요. 면적에 따른 가격 차이를 정규화하기 위해서예요. 가장 신경 쓴 건 누수 차단이에요. 지역 시세지수를 만들 때 현재 월을 빼고 직전 석 달 평균만 쓰도록 해서, 정답 정보가 피처로 새어 들어가지 않게 했어요. 검증도 무작위 분할이 아니라 최근 석 달을 떼어내는 시간 기준 분할이에요.
결과는 평균 오차율 3.26퍼센트, R제곱 0.993이에요. 같은 조건의 기준선은 4.44퍼센트, 릿지는 3.87, 랜덤포레스트는 3.53이라서 운영 모델이 가장 좋았어요.
예측 구간은 처음에 80퍼센트를 목표로 했는데 실제 포함률이 67.6퍼센트였어요. 그래서 등각 보정 배율을 적용해 81.1퍼센트로 맞췄어요.
다만 샘플 데이터는 생성 규칙이 단순해서 R제곱이 높게 나와요. 실데이터에서는 달라질 수 있어서 인증키가 생기면 다시 평가할 계획이에요.""")


def s08(prs):
    s = new_slide(prs)
    header(s, 8, "CORE TECH ③ RECOMMENDATION", "상승률이 아닌 '나에게 맞는' 추천", "조건 수집 → 필터 → 예산·지역 → 입지·인프라 → 가격 경쟁력 → 가중치 → 점수 → Top K (단지당 최대 2건)")
    rows = [["예산 · 지역", "0.20 · 0.15", "0.15 · 0.10"], ["교통·학군·인프라", "0.37", "0.16"], ["가격 경쟁력", "0.18", "0.24"], ["시세 흐름 (±10% 상한)", "0", "0.12"], ["거래 활발도 · 안정성", "0.10", "0.23"]]
    end = grid_table(s, CX, TOP, [2.5, 1.5, 1.5], ["구성요소", "실거주", "투자"], rows, row_h=0.42, head_h=0.4, size=11.5,
                     aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
    bullets(s, CX, end + 0.2, 5.5, 2.0, [("상승률 순위 방지", "시세 흐름은 투자에만, 상한을 두고 변동성(안정성)과 함께 반영"),
                                         ("라이프 태그", "구성 점수 80점 이상만 표시 — 역세권·학세권·슬세권·가성비·시세 안정·거래 활발"),
                                         ("추천 이유 · 주의 사항", "예산 초과·고호가·노후·고전세가율을 자동 표기")], tsize=12.5, bsize=11, gap=5)
    text(s, 6.8, TOP, 5.7, 0.3, "Life Pick — 6개 라이프스타일 페르소나 프리셋", size=13, bold=True, check=False)
    personas = ["신혼부부", "아이 키우는 가족", "1인 직장인", "반려동물과 함께", "여유로운 시니어", "가치 투자자"]
    for i, p in enumerate(personas):
        px, py = 6.8 + (i % 3) * 1.93, TOP + 0.4 + (i // 3) * 0.7
        card(s, px, py, 1.83, 0.6, fill=PLACE)
        text(s, px + 0.08, py, 1.67, 0.6, P(p, align=PP_ALIGN.CENTER), size=11.5, bold=True, anchor=MSO_ANCHOR.MIDDLE, check=False, after=0)
    card(s, 6.8, 3.85, 5.73, 2.7)
    text(s, 7.05, 3.98, 5.3, 0.3, "오프라인 평가 NDCG@10 (시뮬레이션 사용자 23명)", size=12.5, bold=True, check=False)
    bars = [("aptpick 추천", 0.735, CLAY), ("최저가순", 0.480, "B9B1A7"), ("무작위", 0.454, "D6CFC4")]
    for i, (name, v, col) in enumerate(bars):
        by = 4.5 + i * 0.62
        text(s, 7.05, by, 1.4, 0.4, name, size=11.5, anchor=MSO_ANCHOR.MIDDLE, check=False, after=0)
        rect(s, 8.5, by + 0.03, 3.4 * v / 0.8, 0.34, fill=col, line=None)
        text(s, 8.5 + 3.4 * v / 0.8 + 0.08, by, 0.7, 0.4, P(f"{v:.3f}", bold=True), size=12, color=CLAYD if i == 0 else SUB, anchor=MSO_ANCHOR.MIDDLE, check=False, after=0)
    text(s, 7.05, 6.3, 5.3, 0.22, "대리 평가 — 실사용 로그가 쌓이면 재평가", size=10, color=SUB, check=False, after=0)
    footer(s, 8, sample=True)
    notes(s, """
추천은 김모란 님이 알고리즘을, 제가 화면을 맡았어요. 예산과 지역 적합도, 교통·학군·인프라 점수, 가격 경쟁력을 계산해서 가중 평균으로 점수를 내요.
핵심은 실거주와 투자의 가중치를 다르게 둔 거예요. 실거주는 교통·학군·인프라 비중이 0.37인데, 투자는 가격 경쟁력과 거래 활발도, 안정성 쪽으로 무게가 가요. 그리고 상승률 하나로 순위가 정해지지 않도록, 시세 흐름은 투자 목적에만 넣고 플러스 마이너스 10퍼센트 상한을 두고 변동성과 함께 봐요.
이 위에 Life Pick을 얹었어요. 신혼부부, 아이 키우는 가족 같은 여섯 가지 페르소나를 누르면 추천 조건이 미리 채워져요. 추천 엔진은 그대로고 입력만 바뀌는 구조예요. 역세권, 학세권 같은 라이프 태그는 구성 점수가 80점 이상일 때만 붙여서 근거 없는 태그가 나오지 않게 했어요.
오프라인 평가에서 NDCG가 0.735로 무작위 0.454나 최저가순 0.480보다 높았어요. 다만 시뮬레이션 사용자로 한 대리 평가라서, 실사용 로그가 쌓이면 다시 평가할 거예요.""")


def s09(prs):
    s = new_slide(prs)
    header(s, 9, "FEATURE ① MARKET & MAP", "시장을 읽고, 지도로 확인하다", "이오리 님의 지표 정의 + 홍기흥 님의 API + 제가 구현한 시각화")
    picture(s, CX, TOP, 5.75, 2.55, "capture_market.jpg")
    picture(s, 6.78, TOP, 5.75, 2.55, "capture_map.jpg")
    card(s, CX, 4.65, 5.75, 1.9)
    bullets(s, CX + 0.2, 4.78, 5.35, 1.7, [("㎡당가 3개월 이동평균", "전월·전분기·전년 대비 변동률로 소표본 노이즈 완화"), ("전세가율 · 변동성", "면적 보정 전세가율, 거래량-가격 상관"), ("히트맵", "상승 레드 · 하락 블루")], tsize=12.5, bsize=11, gap=5)
    card(s, 6.78, 4.65, 5.75, 1.9)
    bullets(s, 6.98, 4.78, 5.35, 1.7, [("가격 마커 · 지역 클러스터", "확대하면 단지별 실거래 평균가 표시"), ("인프라 레이어", "지하철·학교·병원·마트·공원"), ("목록 동기화", "모바일 지도/목록 전환")], tsize=12.5, bsize=11, gap=5)
    footer(s, 9, sample=True)
    notes(s, """
왼쪽은 시장 분석 화면이에요. 이오리 님이 지표를 정의했는데, 제곱미터당 가격의 3개월 이동평균으로 전월, 전분기, 전년 대비 변동률을 계산해요. 거래가 적은 달의 평균이 널뛰는 노이즈를 줄이려는 선택이에요. 전세가율은 전세와 매매의 제곱미터당 가격으로 면적 차이를 보정했고, 변동성과 거래량 상관도 같이 보여줘요. 지역과 월 단위 히트맵은 상승이 빨강, 하락이 파랑이에요.
오른쪽은 지도 탐색이에요. 지도를 움직이면 그 영역의 단지를 다시 조회하고, 멀리서는 지역 클러스터, 확대하면 단지별 가격 마커가 나와요. 지하철, 학교, 병원 같은 인프라 레이어를 켤 수 있고 목록과 지도가 동기화돼요. 모바일에서는 지도와 목록을 전환해요.
이 화면의 숫자도 전부 샘플 데이터 기준이에요. 왼쪽은 시장 분석 히트맵, 오른쪽은 지도 화면이에요.""")


def s10(prs):
    s = new_slide(prs)
    header(s, 10, "FEATURE ② AUTH & SECURITY", "세 가지 권한, 이중 방어", "홍기흥 님이 설계 — 쓰기 차단은 화면이 아니라 서버가 최종 책임져요")
    roles = [("USER", "일반 사용자", "검색·추천·관심 매물·가격 알림\n이메일 가입 · Google/Naver/Kakao OAuth", PLACE, INK),
             ("TEST_ADMIN", "테스트 관리자", "관리자 메뉴 전체 조회\n쓰기 403 · 개인정보 마스킹", "FBEFE7", CLAYD),
             ("ADMIN", "실제 관리자", "전체 CRUD · 수집 · 모델 재학습\nADMIN_SECRET_KEY 로 진입 · 감사 로그", INK, "FFFFFF")]
    x = CX
    for code, name, desc, fill, fg in roles:
        card(s, x, TOP, 3.77, 1.95, fill=fill, line=INK if fill == INK else LINE)
        chip(s, code, x + 0.22, TOP + 0.2, fill=CLAY if fill != "FBEFE7" else INK, size=10.5)
        text(s, x + 0.22, TOP + 0.62, 3.3, 0.35, name, size=15, bold=True, color=fg, check=False)
        text(s, x + 0.22, TOP + 1.05, 3.33, 0.8, desc, size=11.5, color="D8D2C9" if fill == INK else SUB, line=1.2)
        x += 3.98
    text(s, CX, 4.1, 6, 0.3, "TEST_ADMIN 쓰기 요청의 이중 방어", size=13, bold=True, color=CLAYD, check=False)
    flow = [("1  프런트", "쓰기 버튼 비활성\n'읽기 전용입니다' 안내", PLACE, INK), ("2  미들웨어 (최종 방어선)", "JWT role=test_admin 의\nPOST·PUT·PATCH·DELETE → 403", INK, "FFFFFF"), ("3  의존성", "require_admin_write\nrole == admin 만 허용", PLACE, INK)]
    x = CX
    for t, d, fill, fg in flow:
        card(s, x, 4.5, 3.5, 1.05, fill=fill, line=INK if fill == INK else LINE)
        text(s, x + 0.2, 4.6, 3.1, 0.9, [P(t, size=12.5, bold=True, color=CLAYL if fill == INK else CLAYD, after=3), P(d, size=11, color="D8D2C9" if fill == INK else SUB, after=0)], size=11, line=1.2)
        if x < 7:
            arrow(s, x + 3.52, 5.02, x + 3.72, 5.02, color=CLAY, w=2)
        x += 3.115 + 0.62
    tags = ["PBKDF2-SHA256 200k", "JWT HS256 · role 클레임", "로그인 Rate Limit 20/분", "CORS 도메인 제한", "SQLAlchemy 바인딩", "감사 로그 · IP"]
    x, y = CX, 5.85
    for t in tags:
        w = sum(10.5 * (1.0 if ord(c) > 0x2E80 else 0.62) for c in t) / 72 + 0.32
        if x + w > CX + CW:
            x, y = CX, y + 0.4
        x += chip(s, t, x, y, fill=PLACE, color=INKSUB, size=10.5, h=0.3, line=LINE) + 0.1
    footer(s, 10)
    notes(s, """
권한은 세 가지로 나눴어요. 일반 사용자, 읽기 전용인 테스트 관리자, 그리고 보안 키로 들어가는 실제 관리자예요. 이 구조는 홍기흥 님이 설계했어요.
테스트 관리자는 면접관이나 심사자가 관리자 화면을 안전하게 둘러보도록 만든 계정이에요. 메뉴는 전부 볼 수 있지만 쓰기는 안 되고, 개인정보는 마스킹돼서 보여요.
여기서 중요한 건 방어를 이중으로 했다는 점이에요. 프런트에서는 쓰기 버튼을 비활성화하고 안내 문구를 보여주지만, 그건 사용자 편의일 뿐이에요. 진짜 방어선은 서버 미들웨어예요. 토큰의 역할이 테스트 관리자이면 POST, PUT, PATCH, DELETE를 모두 403으로 막아요. 그리고 그 뒤의 의존성 함수도 admin 역할만 쓰기를 허용해요.
그 밖에 비밀번호는 PBKDF2로 해시하고, 로그인은 분당 20회로 제한하고, 관리자 작업은 감사 로그에 남겨요. 소셜 로그인은 코드는 구현했고, 클라이언트 등록은 설정 단계라는 점도 말씀드려요.""")


def s11(prs):
    s = new_slide(prs)
    header(s, 11, "FEATURE ③ UI/UX DESIGN", "Living Editorial 디자인 시스템", "제가 가장 오래 다듬은 부분 — 따뜻한 잡지 톤 안에 데이터의 신뢰감을 담았어요")
    picture(s, CX, TOP, 5.3, 2.95, "capture_home.jpg")
    picture(s, 6.35, TOP, 1.65, 2.95, "capture_mobile.jpg")
    bullets(s, 8.3, TOP, 4.23, 3.0, [("Living Editorial", "웜 아이보리·잉크·클레이 팔레트, pill 버튼, 사진 밴드"), ("SUIT + Pretendard", "제목·본문 2종, H1 32 ~ Caption 13"),
                                      ("반응형 12컬럼", "Desktop ≥1280 · Tablet ≥768, 모바일은 메뉴 Drawer"), ("신뢰 장치", "'참고 이미지' 라벨, 로드 실패 시 SVG 대체")], tsize=13, bsize=11, gap=6)
    text(s, CX, 5.15, 4, 0.3, "컬러 토큰", size=13, bold=True, check=False)
    sw = [("Ink", INK, "FFFFFF"), ("Ivory", IVORY, INK), ("Clay", CLAY, "FFFFFF"), ("Sage", SAGE, "FFFFFF"), ("상승", UP, "FFFFFF"), ("하락", DOWN, "FFFFFF"), ("보합", FLAT, "FFFFFF"), ("추천", PICK, "FFFFFF"), ("주의", WARN, "FFFFFF")]
    x = CX
    for name, col, fg in sw:
        rect(s, x, 5.55, 1.24, 0.62, fill=col, line=LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
        text(s, x, 5.55, 1.24, 0.62, P(name, align=PP_ALIGN.CENTER), size=11, color=fg, bold=True, anchor=MSO_ANCHOR.MIDDLE, check=False, after=0)
        x += 1.3
    text(s, CX, 6.28, CW, 0.28, "상승 레드·하락 블루·보합 그레이·추천 그린·주의 오렌지 — 의미 색상은 차트·지도·배지에서 일관되게 사용해요.", size=11, color=SUB, check=False)
    footer(s, 11)
    notes(s, """
이 부분은 제가 가장 오래 다듬은 영역이에요. 처음에는 파란 대시보드 느낌이었는데, 집을 고르는 서비스라면 더 따뜻하면서도 숫자는 믿음직해야 한다고 생각해서 잡지 같은 톤으로 전면 개편했어요. 웜 아이보리 배경에 잉크색 글자, 포인트는 클레이 색이고, 제목은 SUIT, 본문은 프리텐다드 두 가지 폰트만 써요.
레이아웃은 12컬럼 그리드에 데스크톱 1280 이상, 태블릿 768 이상 기준이고, 모바일에서는 햄버거 메뉴로 우측 드로어가 열려요. 상승은 빨강, 하락은 파랑 같은 의미 색상은 차트와 지도, 배지에서 똑같이 써서 학습 비용을 줄였어요.
그리고 신뢰를 위한 디테일도 있어요. 단지 사진은 실제 사진이 아니라서 '참고 이미지'라고 라벨을 붙였고, 이미지가 로드 실패하면 SVG 일러스트로 대체돼요. 왼쪽이 메인, 오른쪽이 모바일 화면이에요.""")


def s12(prs):
    s = new_slide(prs)
    header(s, 12, "FEATURE ④ ADMIN & AI REPORT", "백오피스와 검증되는 AI 리포트", "관리자 7개 화면 · 테스트 관리자는 전체 조회, 쓰기는 서버가 차단")
    items = [("데이터 관제", "수집 성공률·결측률·중복률, API 오류 로그, 실데이터/샘플 건수"), ("AI 모델 관제", "버전 이력·MAE/RMSE/MAPE, 재학습, 이상 거래 탐지 결과"),
             ("매물 검수", "승인·반려, 동일 평형·가격·층 중복 의심 그룹 탐지"), ("운영", "회원 권한·활성, 문의 답변, 전체 공지(WebSocket), 감사 로그")]
    for i, (t, d) in enumerate(items):
        x, y = CX + (i % 2) * 3.45, TOP + (i // 2) * 2.2
        card(s, x, y, 3.3, 2.05)
        pin(s, i + 1, x + 0.2, y + 0.2, d=0.34)
        text(s, x + 0.2, y + 0.72, 2.9, 0.32, t, size=14, bold=True, check=False)
        text(s, x + 0.2, y + 1.1, 2.9, 0.9, d, size=11, color=SUB, line=1.2)
    card(s, 7.85, TOP, 4.68, 4.25, fill=INK, line=INK)
    text(s, 8.1, TOP + 0.2, 4.2, 0.35, "Gemini 리포트 — 만들고, 다시 검증한다", size=14, bold=True, color=CLAYL, check=False)
    flow = ["검증된 통계(JSON)만 Gemini 에 전달", "8섹션 구조 · 데이터에 없는 수치 생성 금지", "본문 숫자를 추출해 근거 데이터와 대조", "근거 없는 수치는 화면에 경고 표시"]
    for i, t in enumerate(flow):
        yy = TOP + 0.75 + i * 0.62
        pin(s, i + 1, 8.1, yy, d=0.32)
        text(s, 8.55, yy - 0.02, 3.8, 0.55, t, size=11.5, color="FFFFFF", anchor=MSO_ANCHOR.MIDDLE, line=1.15, after=0)
    text(s, 8.1, TOP + 3.3, 4.2, 0.85, [P("현재 상태", size=11, bold=True, color=CLAYL, after=2), P("Gemini 키 미설정 → 동일 8섹션 구조의 규칙 기반 리포트로 자동 대체 (키 설정 시 즉시 전환)", size=11, color="D8D2C9", after=0)], size=11, line=1.2)
    footer(s, 12)
    notes(s, """
관리자 화면은 일곱 개로 구성했어요. 데이터 관제에서는 수집 성공률, 결측률, 중복률과 오류 로그를 볼 수 있고, AI 모델 관제에서는 모델 버전과 오차 지표를 보고 재학습도 할 수 있어요. 매물은 승인과 반려로 검수하고, 같은 평형·가격·층으로 중복 등록된 의심 매물을 찾아줘요. 운영 메뉴에는 회원 권한, 문의 답변, 전체 공지, 감사 로그가 있어요. 앞서 말한 것처럼 테스트 관리자는 이 화면을 전부 볼 수 있지만 쓰기는 서버가 막아요.
오른쪽은 이오리 님이 만든 AI 리포트예요. 생성형 AI는 그럴듯한 숫자를 만들어낼 수 있어서, 두 겹으로 막았어요. 먼저 Gemini에는 검증된 통계만 넘기고 없는 수치를 만들지 말라고 제약을 걸어요. 그다음 결과 본문의 숫자를 추출해서 근거 데이터와 다시 대조하고, 근거가 없는 숫자는 화면에 경고로 표시해요.
현재는 Gemini 키를 설정하기 전이라 같은 구조의 규칙 기반 리포트가 자동으로 대신하고 있어요.""")


def s13(prs):
    s = new_slide(prs)
    header(s, 13, "DEVOPS & CI/CD", "Deploy Hook 없는 Git 연동 배포", "홍기흥 님이 구축 — 경로별 조건부 배포와 검증 게이트")
    card(s, CX, 3.0, 1.9, 1.3, fill=INK, line=INK)
    text(s, CX + 0.15, 3.12, 1.6, 1.1, [P("git push", size=14, bold=True, color="FFFFFF", after=2), P("main 브랜치", size=11.5, color="D8D2C9", after=0)], line=1.2, anchor=MSO_ANCHOR.MIDDLE)
    card(s, 3.35, 2.75, 2.9, 1.8, fill="FBEFE7", line=CLAY)
    text(s, 3.55, 2.88, 2.5, 1.6, [P("GitHub Actions 검증", size=13.5, bold=True, color=CLAYD, after=4), P("백엔드 pytest 19 · AI pytest 4\n프런트 2모드 빌드\nDocker 빌드 · compose 검증", size=11, color=INKSUB, after=0)], line=1.2)
    arrow(s, 2.72, 3.65, 3.32, 3.65, color=CLAY, w=2)
    targets = [("Render (API · 프런트)", "autoDeployTrigger: checksPass\nbuildFilter 경로별 개별 배포"), ("Netlify (데모)", "Git 연동 · ignore 경로 필터\nfrontend/ 변경 시만 빌드"), ("AWS EC2 (예정)", "SSH 릴리스 전환 → Health Check\n실패 시 자동 롤백 · Secrets 없으면 건너뜀")]
    for i, (t, d) in enumerate(targets):
        y = TOP + i * 1.05
        card(s, 6.85, y, 5.68, 0.93, dash=(i == 2), line="B9B1A7" if i == 2 else LINE)
        text(s, 7.05, y + 0.1, 5.3, 0.8, [P(t, size=12.5, bold=True, after=2), P(d, size=10.5, color=SUB, after=0)], line=1.15)
        arrow(s, 6.28, 3.65, 6.82, y + 0.46, color=CLAY, w=1.75)
    bullets(s, CX, 5.3, 5.5, 1.3, [("Deploy Hook 0개", "Render·Netlify 모두 Git 연동 Auto-Deploy 사용"), ("교착 회피", "push 워크플로는 검증만, 배포 확인은 health 잡(주기·수동)으로 분리")], tsize=12.5, bsize=11, gap=4)
    bullets(s, 6.85, 5.3, 5.68, 1.3, [("Mock 청크 제거", "VITE_USE_MOCK 상수 치환으로 운영 번들에서 제외"), ("현재 상태", "워크플로 3종 모두 통과 · Netlify·Render 서비스 확인")], tsize=12.5, bsize=11, gap=4)
    footer(s, 13)
    notes(s, """
배포는 홍기흥 님이 구축했고, 원칙은 배포 훅을 쓰지 않는다는 거였어요. Render와 Netlify 모두 GitHub 저장소를 직접 연결해서 자동 배포가 돌아가고, 시크릿 URL을 관리할 필요가 없어요.
흐름은 이래요. main에 push하면 GitHub Actions가 먼저 검증해요. 백엔드와 AI 테스트, 프런트 두 가지 모드 빌드, 도커 빌드까지요. Render는 체크가 통과해야만 배포하도록 설정했고, 경로 필터 덕분에 프런트만 바뀌면 프런트만 배포돼요. Netlify도 프런트 디렉터리가 바뀔 때만 빌드해요. AWS는 SSH로 릴리스를 올리고 헬스체크를 하고 실패하면 이전 버전으로 롤백하도록 만들었는데, 서버와 시크릿이 아직 없어서 그 단계는 자동으로 건너뛰어요.
하나 더 말씀드리고 싶은 건 교착 문제예요. 배포 완료까지 기다리는 워크플로를 만들면 Render가 그 체크가 끝나길 기다려서 서로 영원히 기다리게 돼요. 그래서 검증과 배포 상태 확인을 분리했어요. 이건 다음 슬라이드의 트러블슈팅에서 더 말씀드릴게요.""")


def s14(prs):
    s = new_slide(prs)
    header(s, 14, "TROUBLESHOOTING", "측정으로 찾고, 근거로 고쳤다", "개선 전후 수치를 남긴 문제 4건")
    cases = [("이상치 탐지 정밀도 13%", "층·향 차이로 생기는 정상 편차(±10%)까지 이상으로 탐지", "최소 편차 15% 조건 추가 (김모란)", "정밀도 0.130 → 0.655 (재현율 0.837)"),
             ("80% 구간이 실제로는 67.6%", "분위수 회귀가 구간을 지나치게 좁게 예측", "holdout 기반 분할 등각 배율 ×1.5 보정", "포함률 81.1% (보정·측정 분리는 후속 과제)"),
             ("Render checksPass 교착", "push 워크플로가 배포 완료를 기다리면 Render 도 그 체크를 기다림", "검증 잡과 health 잡(주기·수동) 분리, 규칙 문서화", "배포 정상 동작, 상태 확인은 별도 잡"),
             ("Render 무료 플랜 기동 무응답", "시드·통계·학습을 마친 뒤에야 포트를 열고, 루트 Dockerfile 부재", "적재·학습을 백그라운드로 분리 + 루트 Dockerfile 추가", "운영 API tidb/mysql 연결·data_ready 확인")]
    for i, (t, cause, fix, res) in enumerate(cases):
        x, y = CX + (i % 2) * 5.93, TOP + (i // 2) * 2.35
        card(s, x, y, 5.8, 2.2)
        pin(s, i + 1, x + 0.2, y + 0.18, d=0.34)
        text(s, x + 0.68, y + 0.16, 4.9, 0.4, t, size=13.5, bold=True, anchor=MSO_ANCHOR.MIDDLE, check=False)
        text(s, x + 0.2, y + 0.68, 5.4, 1.45, [P(R("원인  ", bold=True, color=SUB), R(cause), after=4), P(R("해결  ", bold=True, color=CLAYD), R(fix), after=4),
                                              P(R("결과  ", bold=True, color=SAGE), R(res, bold=True, color=PICK), after=0)], size=11, line=1.2)
    footer(s, 14, sample=True)
    notes(s, """
트러블슈팅은 네 가지만 골라서 말씀드릴게요. 앞의 두 개는 김모란 님이 평가 스크립트로 직접 찾아낸 문제예요.
첫째, 이상치 탐지의 정밀도가 13퍼센트밖에 안 됐어요. 원인을 보니 층이나 향 차이로 생기는 정상적인 가격 편차까지 이상치로 잡고 있었어요. 최소 편차 15퍼센트 조건을 추가해서 정밀도를 0.655까지 올렸고 재현율은 0.837을 유지했어요.
둘째, 80퍼센트 예측 구간이 실제로는 67.6퍼센트만 맞았어요. 분위수 회귀가 너무 좁게 예측한 거라서 등각 보정으로 81.1퍼센트까지 맞췄어요. 다만 보정과 측정을 같은 데이터로 해서 낙관적일 수 있다는 점은 후속 과제로 적어 뒀어요.
셋째, 앞서 말한 Render 배포 교착이에요. 검증 잡과 상태 확인 잡을 분리해서 풀었고 규칙으로 문서화했어요.
넷째, Render 무료 플랜에서 서버가 응답하지 않았어요. 데이터 적재와 모델 학습이 끝나야 포트를 여는 구조인 데다 루트에 도커파일이 없었어요. 적재와 학습을 백그라운드로 돌리고 도커파일을 추가했더니 지금은 운영 API가 TiDB에 연결된 상태로 정상 응답해요.

[예상 꼬리질문 1] R제곱 0.993은 과적합 아닌가요?
→ 시간 기준으로 최근 석 달을 떼어 검증해서 누수는 막았어요. 다만 샘플 데이터는 생성 규칙이 단순해서 R제곱이 높게 나오는 게 맞아요. 그래서 이 수치를 실제 성능으로 말하지 않고, 실데이터로 재평가하는 걸 로드맵 1순위로 두었어요.

[예상 꼬리질문 2] TEST_ADMIN을 우회해 쓰기 요청을 직접 보내면요?
→ 프런트 버튼을 우회해도 서버 미들웨어가 토큰의 role을 보고 POST·PUT·PATCH·DELETE를 403으로 막고, 뒤의 의존성 함수도 admin만 허용해요. 테스트 코드로 쓰기 요청이 403 READ_ONLY인지 검증했어요.""")


def s15(prs):
    s = new_slide(prs)
    header(s, 15, "RETROSPECTIVE & ROADMAP", "배운 점과 다음 단계")
    card(s, CX, TOP - 0.1, 5.4, 4.7, fill=INK, line=INK)
    text(s, CX + 0.3, TOP + 0.15, 4.8, 1.6, [P("숫자는 출처와 함께,", size=22, bold=True, color="FFFFFF", after=0), P(R("AI 는 측정한 만큼만", color=CLAYL), R(" 말한다", color="FFFFFF"), size=22, bold=True, after=0)], line=1.2, check=False)
    bullets(s, CX + 0.3, TOP + 1.55, 4.8, 3.0, [("측정이 개선을 이끈다", "평가 스크립트가 찾은 두 문제를 수치로 고쳤어요"), ("정직한 표기가 신뢰다", "샘플·미연동은 화면과 문서에 그대로 밝혔어요"),
                                               ("방어는 서버에서", "프런트는 편의, 권한의 최종 책임은 백엔드")], tsize=13, bsize=11, dark=True, gap=6)
    road = ["공공데이터 인증키 → 실거래 적재 · 샘플 삭제 · 재평가", "생활 인프라 실데이터 연동 (Kakao Local)", "Gemini · OAuth 실연동", "보정용 데이터 분리 · 예측 vs 실거래 드리프트 모니터링",
            "AWS EC2 가동 (스크립트 준비 완료)", "실사용 로그 기반 추천 재평가"]
    text(s, 6.55, TOP - 0.1, 5.9, 0.35, "로드맵", size=15, bold=True, color=CLAYD, check=False)
    for i, t in enumerate(road):
        y = TOP + 0.35 + i * 0.7
        pin(s, i + 1, 6.55, y + 0.07, d=0.34, fill=CLAY if i == 0 else INK)
        card(s, 7.05, y, 5.48, 0.6, fill="FBEFE7" if i == 0 else CARD, line=CLAY if i == 0 else LINE)
        text(s, 7.2, y, 5.2, 0.6, t, size=11.5, bold=(i == 0), anchor=MSO_ANCHOR.MIDDLE, line=1.15, after=0)
    footer(s, 15)
    notes(s, """
돌아보면 가장 크게 배운 건 이 문장이에요. 숫자는 출처와 함께, AI는 측정한 만큼만 말한다.
평가 스크립트가 없었다면 이상치 탐지가 13퍼센트 정밀도라는 것도, 예측 구간이 67퍼센트만 맞는다는 것도 몰랐을 거예요. 측정이 개선을 이끌었어요. 그리고 샘플 데이터인 것, 아직 연동하지 않은 것을 화면과 문서에 그대로 밝히는 게 오히려 신뢰를 준다고 생각했어요. 권한도 프런트는 편의일 뿐이고 최종 책임은 서버가 진다는 원칙을 지켰어요.
다음 단계로는 첫째가 공공데이터 인증키를 받아 실거래를 적재하고, 샘플을 지우고, 모델을 다시 평가하는 거예요. 이어서 생활 인프라 실데이터 연동, Gemini와 OAuth 실연동, 보정용 데이터 분리와 예측 대비 실거래 드리프트 모니터링, AWS 서버 가동, 마지막으로 실사용 로그 기반의 추천 재평가예요.

[예상 꼬리질문 3] 추천 평가가 시뮬레이션인데 의미가 있나요?
→ 실제 사용자 피드백이 아니라 대리 평가라서 절대 성능으로 말하지 않아요. 같은 후보를 무작위·최저가순과 비교해서 가중치 설계가 순서를 개선하는지 확인하는 용도예요. 서비스 운영 후 관심 등록·클릭 로그가 쌓이면 그 데이터로 재평가할 계획이에요.""")


def s16(prs):
    s = new_slide(prs, dark=True)
    blueprint_grid(s)
    text(s, 0.8, 0.8, 4.0, 1.2, P("Q&A", size=66, bold=True, color=CLAY, after=0), check=False)
    text(s, 0.8, 2.15, 4.0, 0.6, "감사합니다", size=30, bold=True, color="FFFFFF", check=False)
    text(s, 0.8, 3.0, 4.0, 1.6, [P("박미금 · 김모란", size=14, color="D8D2C9", after=4), P("이오리 · 홍기흥", size=14, color="D8D2C9", after=8), P("발표자 박미금", size=12, color=CLAYL, bold=True, after=0)], line=1.2, check=False)
    card(s, 5.0, 0.8, 4.0, 5.55, fill=INKSUB, line="4A4541")
    text(s, 5.25, 0.98, 3.5, 0.35, "라이브 데모 동선", size=15, bold=True, color=CLAYL, check=False)
    demo = ["메인 → Life Pick '아이 키우는 가족'", "추천 결과 · 점수 · 라이프 태그", "단지 상세 — 실거래 · 호가 · AI 적정가", "AI 가격 예측 — 범위 · 모델 성능 공개", "테스트 관리자 로그인 → 관리자 조회", "쓰기 시도 → 버튼 비활성 · 403 READ_ONLY"]
    for i, t in enumerate(demo):
        y = 1.55 + i * 0.78
        pin(s, i + 1, 5.25, y, d=0.36)
        text(s, 5.75, y - 0.04, 3.1, 0.55, t, size=11.5, color="FFFFFF", anchor=MSO_ANCHOR.MIDDLE, line=1.15, after=0)
    text(s, 9.3, 0.8, 3.23, 0.35, "링크", size=15, bold=True, color=CLAYL, check=False)
    text(s, 9.3, 1.25, 3.23, 2.2, [P(R("데모  ", bold=True, color="FFFFFF"), R("aptpick.netlify.app", color="D8D2C9"), after=7), P(R("운영  ", bold=True, color="FFFFFF"), R("aptpick.onrender.com", color="D8D2C9"), after=7),
                                  P(R("API  ", bold=True, color="FFFFFF"), R("aptpick-api.onrender.com/docs", color="D8D2C9"), after=7), P(R("AWS  ", bold=True, color="FFFFFF"), R("aptpick.duckdns.org (구성 예정)", color="D8D2C9"), after=7),
                                  P(R("GitHub  ", bold=True, color="FFFFFF"), R("fsclass-n/aptpick", color="D8D2C9"), after=0)], size=11, line=1.2)
    qr(s, 9.3, 3.7, 1.55, "https://github.com/fsclass-n/aptpick")
    qr(s, 10.98, 3.7, 1.55, "https://aptpick.netlify.app")
    text(s, 9.3, 5.28, 1.55, 0.3, "GitHub", size=11, bold=True, color="FFFFFF", align=PP_ALIGN.CENTER, check=False, after=0)
    text(s, 10.98, 5.28, 1.55, 0.3, "라이브 데모", size=11, bold=True, color="FFFFFF", align=PP_ALIGN.CENTER, check=False, after=0)
    text(s, 9.3, 5.75, 3.23, 0.8, "테스트 관리자: 로그인 화면의 '테스트 관리자' 버튼 — 읽기 전용, 개인정보 마스킹", size=11, color="B9B1A7", line=1.2, check=False)
    footer(s, 16, dark=True)
    notes(s, """
발표를 마무리할게요. 경청해 주셔서 감사합니다. 질문 받기 전에 시연 동선을 간단히 안내드릴게요.
먼저 메인에서 Life Pick의 '아이 키우는 가족'을 눌러서 조건이 채워지는 걸 보여드리고, 추천 결과의 점수와 라이프 태그를 확인해요. 그다음 단지 상세에서 실거래와 호가, AI 적정가가 어떻게 구분돼 보이는지, AI 가격 예측에서는 예측 범위와 모델 성능이 공개되는 걸 보여드릴게요.
마지막으로 로그인 화면에서 테스트 관리자 버튼으로 들어가 관리자 화면을 둘러보고, 쓰기를 시도하면 버튼이 비활성화되고 서버가 403으로 막는 것까지 확인할 수 있어요.
링크와 QR 두 개(GitHub, 라이브 데모)는 화면 오른쪽에 있어요. 질문 편하게 해 주세요. 샘플 데이터 기준 수치나 아직 연동하지 않은 부분도 솔직하게 답변드릴게요.""")


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    for fn in (s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16):
        fn(prs)
    prs.core_properties.title = "aptpick 프로젝트 발표자료"
    prs.core_properties.author = "aptpick 팀 (박미금 · 김모란 · 이오리 · 홍기흥)"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f"saved {OUT} ({len(prs.slides)} slides)")
    print("\n".join(WARNINGS) or "텍스트 넘침 경고 없음")


if __name__ == "__main__":
    main()
