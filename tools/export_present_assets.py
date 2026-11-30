# -*- coding: utf-8 -*-
"""docs/프로젝트_발표자료.pptx → present.html용 자산(assets/slides) 생성

- 슬라이드 이미지: PowerPoint(COM)로 1920x1080 PNG 내보내기 → ffmpeg로 JPG 변환
- 발표 노트·제목: python-pptx로 추출 → assets/slides/slides.js (window.SLIDES)
PPTX를 고친 뒤 이 스크립트를 다시 실행하면 온라인 발표 화면이 갱신됩니다.
필요: Windows + PowerPoint, ffmpeg, python-pptx   실행: python tools/export_present_assets.py
"""
import json
import os
import subprocess
import sys
import tempfile

from pptx import Presentation
from pptx.util import Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PPTX = os.path.join(ROOT, "docs", "프로젝트_발표자료.pptx")
OUT = os.path.join(ROOT, "assets", "slides")
os.makedirs(OUT, exist_ok=True)
TITLES = [
    "aptpick — 데이터로 분석하고, AI로 찾는 나에게 맞는 부동산",
    "흩어진 가격, 근거 없는 정보, 동떨어진 매물",
    "검색에서 추천까지, 모든 숫자에 출처를",
    "한 번 빌드, 세 곳으로 나뉘는 배포 구조",
    "왜 이 스택을 선택했나",
    "공공 실거래를 믿을 수 있게 적재하기",
    "누수를 막은 AI 적정가 추정",
    "상승률이 아닌 '나에게 맞는' 추천",
    "시장을 읽고, 지도로 확인하다",
    "세 가지 권한, 이중 방어",
    "Living Editorial 디자인 시스템",
    "백오피스와 검증되는 AI 리포트",
    "Deploy Hook 없는 Git 연동 배포",
    "측정으로 찾고, 근거로 고쳤다",
    "배운 점과 다음 단계",
    "Q&A · 감사합니다",
]
tmp = os.path.join(tempfile.gettempdir(), "present_export")
os.makedirs(tmp, exist_ok=True)
for f in os.listdir(tmp):
    os.remove(os.path.join(tmp, f))

ps = (
    "$p=New-Object -ComObject PowerPoint.Application;"
    f"$d=$p.Presentations.Open('{PPTX}',1,0,0);"
    f"$d.Export('{tmp}','PNG',1920,1080);$d.Close();$p.Quit()"
)
subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)

prs = Presentation(PPTX)
slides = []
for i, s in enumerate(prs.slides, 1):
    png = os.path.join(tmp, f"슬라이드{i}.PNG")
    jpg = os.path.join(OUT, f"s{i:02d}.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png, "-q:v", "3", jpg], check=True)
    best, size = "", 0
    for sh in s.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip():
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    if r.font.size and r.font.size > size and r.text.strip():
                        best, size = r.text.strip(), r.font.size
    title = TITLES[i - 1] if i <= len(TITLES) else best
    notes = s.notes_slide.notes_text_frame.text.strip() if s.has_notes_slide else ""
    slides.append({"img": f"assets/slides/s{i:02d}.jpg", "title": title, "notes": notes})

with open(os.path.join(OUT, "slides.js"), "w", encoding="utf-8") as f:
    f.write("/* 자동 생성: tools/export_present_assets.py — 직접 수정하지 마세요 */\n")
    f.write("window.SLIDES = " + json.dumps(slides, ensure_ascii=False, indent=1) + ";\n")
print(f"{len(slides)} slides ->", OUT)
