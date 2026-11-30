# -*- coding: utf-8 -*-
"""단계별 진행일지·산출물 HWPX 생성 + PDF 변환.

- 템플릿: E:/wi/git/jobpick/docs 의 HWPX (표 양식·기간·보고자 등 메타데이터 유지)
- 진행일지: 템플릿의 빈 내용 셀만 실제 작업 내용으로 채움
- 산출물: 빈 문서에 단계별 산출 내용을 표준 문서 스타일로 작성
- PDF: docs/pdf/ 에 Edge 헤드리스 인쇄로 변환

실행: PYTHONIOENCODING=utf-8 .venv/Scripts/python scripts/build_stage_docs.py
"""
import html
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = Path("E:/wi/git/jobpick/docs")
LOG_DIR = ROOT / "docs" / "프로젝트_진행일지"
OUT_DIR = ROOT / "docs" / "산출물"
PDF_DIR = ROOT / "docs" / "pdf"
WORK = Path(tempfile.mkdtemp(prefix="hwpx_"))

STAGES = ["기획분석", "설계", "구현", "배포", "피드백"]
LOG_SRC = [TPL / f"프로젝트_진행일지_{i}단계_{n}.hwpx" for i, n in enumerate(STAGES, 1)]
DEL_SRC = [TPL / "산출물" / f"0{i}_{n}_산출물.hwpx" for i, n in enumerate(STAGES, 1)]

TEAM = "박미금(조장·PM·Frontend), 김모란(AI 모델링), 이오리(데이터 수집·분석), 홍기흥(Backend·Infra)"
SUBJECT = "aptpick — 공공 실거래 데이터와 AI로 나에게 맞는 아파트를 찾는 부동산 플랫폼"

# 진행일지 빈 셀 → (라벨 셀 순번, 내용 셀 순번): 5/6 주제, 7/8 팀원, 9/10 수행과제, 11/12 도달목표,
# 13/14 지시사항, 15/16 수행사항, 17/18 미수행사항, 19/20 수행결과, 21/22 마감회의, 23/24 문제점, 25/26 미해결, 27/28 차기 주제
LOG_CELL = {"주제": 6, "팀원": 8, "수행과제": 10, "도달목표": 12, "지시사항": 14, "수행사항": 16, "미수행사항": 18,
            "수행결과": 20, "마감회의": 22, "문제점": 24, "미해결사항및과제": 26, "차기주제": 28}

LOGS = [
    {"주제": SUBJECT, "팀원": TEAM,
     "수행과제": ["프로젝트 주제 선정 및 요구사항 정의", "수집 데이터 소스(공공데이터) 조사", "서비스 컨셉·범위 확정"],
     "도달목표": "요구사항 정의서 완성 및 서비스 컨셉(3단 가격 구분·Life Pick) 확정",
     "지시사항": ["B2C 주거 수요자용 서비스로 범위 한정", "실거래가·호가·AI 추정가는 반드시 구분 표시",
                "모든 통계·AI 결과에 데이터 기준일과 출처 표시"],
     "수행사항": ["주제 선정 — aptpick(데이터로 분석하고, AI로 찾는 나에게 맞는 부동산)",
                "요구사항 정의서 작성(FR-01~16, NFR-01~06, 상태 표기 기준 포함)",
                "국토교통부 매매·전월세 OpenAPI 명세 조사 및 수집 항목 정리",
                "Life Pick 6개 생활 유형 페르소나(신혼부부·아이 키우는 가족·1인 직장인 등) 정의",
                "기술 스택 후보 비교 — FastAPI·React·TiDB 선정 근거 정리"],
     "미수행사항": "공공데이터포털 인증키 발급 신청(발급 소요 기간으로 후속 단계 이관)",
     "수행결과": "요구사항 정의서 완성, 서비스 컨셉과 데이터 원칙(출처·기준일·샘플 표기) 확정",
     "마감회의": "인증키 발급 전까지 가상 샘플 데이터로 개발하되 전 화면에 샘플 표기하기로 합의",
     "문제점": "인증키 없이는 실제 시세로 검증할 수 없어 평가가 샘플 데이터 기준으로 한정됨",
     "미해결사항및과제": "DATA_GO_KR_API_KEY 발급 신청, 매물(호가) 데이터 확보 방안 검토",
     "차기주제": "시스템 아키텍처·데이터베이스·화면 설계"},
    {"주제": SUBJECT, "팀원": TEAM,
     "수행과제": ["시스템 아키텍처·DB·API·화면·AI 모델 설계", "권한 모델(3종)과 데이터 거버넌스 설계"],
     "도달목표": "설계 문서 완성 — 시스템 아키텍처·DB·화면·AI 모델 설계서",
     "지시사항": ["백엔드는 FastAPI 계층 구조(routers·services·repositories)로 설계",
                "권한은 user·test_admin·admin 3종, 쓰기 차단은 서버가 최종 책임",
                "실데이터(molit)와 가상 샘플(sample)을 source 컬럼으로 구분"],
     "수행사항": ["배포 아키텍처 설계 — 브라우저 Mock 데모·Render 운영·AWS EC2(예정) 3계층",
                "DB 24개 테이블 설계 — 실거래·호가 테이블 분리, source_key 해시 중복 방지",
                "API 76개 엔드포인트 설계(인증·검색·지도·통계·예측·추천·관리자)",
                "화면 설계서 작성 — 디자인 시스템·GNB·14개 화면 구성",
                "가격 예측·맞춤 추천·이상 거래 탐지 모델 설계(누수 방지·평가 방식 포함)"],
     "미수행사항": "없음",
     "수행결과": "시스템 아키텍처 설계서·데이터베이스 설계서·화면 설계서·AI 모델 설계서 완성",
     "마감회의": "관리자 권한을 화면에서만 막으면 우회 가능 → 백엔드 미들웨어 403을 최종 방어선으로 확정",
     "문제점": "호가 데이터는 포털 수집이 불가해 관리자 등록·제휴 전제로 범위를 명시해야 함",
     "미해결사항및과제": "Kakao 지도·Local API 키 발급(OSM 기본 대체), 매물 등록 플로우 구체화",
     "차기주제": "백엔드·프런트엔드·AI 모델 구현"},
    {"주제": SUBJECT, "팀원": TEAM,
     "수행과제": ["백엔드 API·프런트엔드 UI·AI 모델 구현", "샘플 데이터 시드·수집기 구현", "단위·통합 테스트"],
     "도달목표": "전 화면·전 API가 동작하는 시연 가능 버전 완성",
     "지시사항": ["샘플 데이터 사용 시 모든 화면에 표기 필수",
                "백엔드 라우트·권한 규칙 변경 시 브라우저 Mock도 동일하게 동기화",
                "테스트 관리자는 조회만 가능하고 쓰기는 서버 403"],
     "수행사항": ["FastAPI 백엔드 구현 — 76 엔드포인트, JWT·OAuth 흐름, 읽기 전용 미들웨어, WebSocket 알림",
                "React 19 프런트엔드 14개 화면 구현 + Netlify용 브라우저 Mock 서버",
                "TiDB 스키마·SQLite 대체, 샘플 시드, 국토부 수집기(검증·중복 제거·이력) 구현",
                "가격 예측(MAPE 3.26%)·추천(NDCG@10 0.735)·이상치(정밀도 0.65) 모델 구현·평가(샘플 기준)",
                "Living Editorial 디자인 시스템으로 UI 전면 개편, Life Pick 페르소나 추천",
                "백엔드 pytest·AI 테스트 통과, Playwright 화면 점검으로 콘솔 오류 수정"],
     "미수행사항": "OAuth Client·Gemini API 키 연동(키 발급 대기)",
     "수행결과": "로컬·Netlify 데모에서 전 기능 동작 확인, 백엔드·AI 테스트 통과",
     "마감회의": "이상치 정밀도 0.13→0.65, 예측구간 포함률 67.6%→81.1% 개선 내역 검토 완료",
     "문제점": "Netlify 데모는 서버가 없어 브라우저 Mock(snapshot) 서버를 별도 구축해야 했음",
     "미해결사항및과제": "실데이터 적재 후 모델 재평가, OAuth 리디렉션 URI 등록",
     "차기주제": "배포·CI/CD·문서화·발표 산출물"},
    {"주제": SUBJECT, "팀원": TEAM,
     "수행과제": ["클라우드 배포·CI/CD 구성", "발표자료·시연 영상·포트폴리오 제작", "GitHub Pages 온라인 발표 환경"],
     "도달목표": "Netlify·Render 자동 배포, Pages 포트폴리오·온라인 발표, 발표 산출물 완성",
     "지시사항": ["Deploy Hook 없이 Git 연동 배포, 경로별 조건부 빌드·배포",
                "발표자료·영상에서 샘플 수치는 반드시 '가상 샘플 데이터 기준' 표기"],
     "수행사항": ["render.yaml(checksPass·buildFilter)·netlify.toml·GitHub Actions 3종 구성",
                "AWS EC2 배포 스크립트(bootstrap·SSL·롤백) 준비, Secrets 미설정 시 건너뜀 처리",
                "발표자료 PPTX 16장 제작 — 발표 대본 노트·QR 코드·실제 화면 캡처 포함",
                "10분 발표·시연 영상 제작 — 합성 음성(여성), Playwright 자동 녹화, 자막·챕터",
                "GitHub Pages 포트폴리오(아파트 콘셉트) + 온라인 발표 화면(present.html) 배포·검증"],
     "미수행사항": "AWS EC2 실배포(GitHub Secrets 미등록 — 구성 예정 상태)",
     "수행결과": "데모(Netlify)·운영(Render)·API 문서 3개 주소 라이브, 포트폴리오 공개, 발표자료·영상 완성",
     "마감회의": "영상·발표 수치가 모두 샘플 기준임을 표기했는지 전수 확인",
     "문제점": "Render 무료 플랜의 콜드 스타트 → 헬스체크 잡·화면 안내 문구로 보완",
     "미해결사항및과제": "EC2 Secrets 등록 후 AWS 배포, Gemini·OAuth 키 등록",
     "차기주제": "피드백 반영·최종 정리·회고"},
    {"주제": SUBJECT, "팀원": TEAM,
     "수행과제": ["평가 기반 개선 내역 확정", "트러블슈팅·회고 정리", "진행일지·산출물 완성 및 PDF 변환"],
     "도달목표": "개선 수치 문서화, 전 산출물 완성·PDF 변환·GitHub 반영",
     "지시사항": ["구현되지 않은 기능은 완료로 기록하지 않음",
                "모든 성능 수치에 '가상 샘플 데이터 기준' 명시 유지"],
     "수행사항": ["AI 개선 수치 확정 — 이상치 정밀도 0.13→0.65, 예측구간 67.6%→81.1%, NDCG 0.735",
                "트러블슈팅 4건 정리(누수·오탐·구간 미달·Mock 동기화)와 근거 수치 정리",
                "단계별 진행일지·단계 산출물 5종 작성 및 HWPX·PDF 변환",
                "발표자료·영상·포트폴리오·온라인 발표 최종 검수 후 GitHub 반영"],
     "미수행사항": "실데이터 기반 재평가(인증키 발급 후 수행 예정)",
     "수행결과": "발표 가능 수준의 산출물 일괄 완성, PDF 변환 및 배포 검증",
     "마감회의": "회고 확정 — 숫자는 출처와 함께, AI는 측정한 만큼만 말한다",
     "문제점": "실제 매물(호가) 데이터가 없어 등록·제휴 전제를 문서에 명시하는 방식으로 해결",
     "미해결사항및과제": "실거래 실데이터 적재·재학습, Kakao POI 연동, OAuth·Gemini 키 등록",
     "차기주제": "(프로젝트 종료) 운영 개선 및 실데이터 전환"},
]

# 산출물 블록: ("h1"|"h2"|"p"|"ul"|"cap", text) | ("table", [헤더], [행], [정렬코드])
DOCS = [
    [("p", "본 산출물은 aptpick 프로젝트 1단계(기획·분석)의 산출 내용을 정리한 문서입니다. 기간: 2026.11.23 ~ 11.24."),
     ("h1", "1. 기획 배경 및 문제 정의"),
     ("p", "부동산 정보는 실거래가·호가·AI 추정가가 섞여 제공되고, 출처 없는 전망이 많아 이용자가 숫자를 신뢰하기 어렵습니다. "
           "또한 '나의 생활 조건'에 맞는 아파트를 찾는 과정은 대부분 수작업 비교에 의존합니다."),
     ("ul", ["실거래가(계약)와 호가(등록)가 구분 없이 노출되어 가격 해석이 어려움",
             "AI 추정치에 기준일·범위·한계가 없어 신뢰 근거가 부족함",
             "학군·교통·예산 등 생활 조건을 반영한 개인화 추천이 없음"]),
     ("h1", "2. 서비스 컨셉"),
     ("table", ["항목", "내용"],
      [["서비스명", "aptpick — 데이터로 분석하고, AI로 찾는 나에게 맞는 부동산"],
       ["핵심 철학", "모든 숫자에 출처·기준일을 붙인다. 데이터가 없으면 만들지 않는다"],
       ["3단 가격 구분", "실거래(계약 가격) · 호가(등록 매물) · AI 추정가(통계 추정)"],
       ["Life Pick", "생활 유형(페르소나) 선택 → 조건 자동 채움 → 근거 있는 추천"],
       ["대상", "주택 구매자·전월세 수요자·투자자(B2C), 공인중개사·기업(B2B 관리)"]],
      ["c", "l"]),
     ("h1", "3. 요구사항 정의 요약"),
     ("p", "기능 요구사항 FR-01~16, 비기능 요구사항 NFR-01~06을 정의했습니다. 대표 항목은 다음과 같습니다."),
     ("table", ["분류", "항목", "요약"],
      [["기능", "통합 검색·지도", "필터·정렬·클러스터·인프라 레이어, 호가/실거래 탭"],
       ["기능", "시장 분석", "㎡당가·전세가율·변동성·히트맵·지역 비교, 기준일 표시"],
       ["기능", "AI 가격 예측", "추정가·범위·신뢰도·모델 버전·한계 표기"],
       ["기능", "AI 맞춤 추천", "8단계 알고리즘·점수 구성 요소·이유·주의 사항"],
       ["기능", "관리자", "회원·매물·수집 관제·모델 관제·감사 로그(테스트 관리자 읽기 전용)"],
       ["비기능", "보안·신뢰", "JWT·해시·Rate Limit·마스킹·감사 로그, 출처·기준일 표기"]],
      ["c", "c", "l"]),
     ("h1", "4. 페르소나(Life Pick)"),
     ("table", ["페르소나", "자동 채움 조건(예)"],
      [["신혼부부", "교통·예산 가중치 ↑, 소형~중형 평형"],
       ["아이 키우는 가족", "학군·공원 인프라 ↑, 넓은 평형"],
       ["1인 직장인", "통근 교통 ↑, 소형 평형·역세권"],
       ["반려동물과 함께", "공원·산책 인프라 ↑"],
       ["여유로운 시니어", "병원·마트 접근성 ↑, 저층"],
       ["가치 투자자", "가격 경쟁력·거래 활발도 ↑"]],
      ["c", "l"]),
     ("h1", "5. 데이터 소스 조사"),
     ("ul", ["국토교통부 아파트 매매·전월세 실거래가 OpenAPI(공공데이터포털) — 주 수집원으로 확정",
             "매물(호가): 외부 포털 수집 불가 → 관리자 등록·중개 제휴 전제로 설계",
             "생활 인프라 POI: Kakao Local(예정), 키 미발급 시 샘플 표기"]),
     ("h1", "6. 산출물 목록"),
     ("ul", ["요구사항 정의서 (docs/산출물/요구사항_정의서.md)", "프로젝트 진행일지 1단계(HWPX)",
             "서비스 컨셉·페르소나·데이터 소스 조사 정리(본 문서)"]),
     ("cap", "※ 공공데이터 인증키 미발급으로 모든 분석·평가 수치는 가상 샘플 데이터 기준입니다.")],
    [("p", "본 산출물은 aptpick 프로젝트 2단계(설계)의 산출 내용을 정리한 문서입니다. 기간: 2026.11.25 ~ 11.27."),
     ("h1", "1. 시스템 아키텍처"),
     ("table", ["계층", "구성", "배포"],
      [["프런트엔드", "React 19 · Vite · Tailwind v4 (SPA)", "Netlify(데모·Mock) · Render Static(운영) · AWS EC2(예정)"],
       ["백엔드", "FastAPI · 계층 구조(routers/services/repositories)", "Render Web Service(Docker)"],
       ["데이터", "TiDB Cloud aptpick(MySQL 호환) · 로컬 SQLite 대체", "TLS 접속, DB 자동 생성"],
       ["AI", "가격 예측·추천·이상치(로컬 학습, 결과 테이블 저장)", "ai/ 모듈, 모델 버전 관리"]],
      ["c", "l", "l"]),
     ("h1", "2. 데이터베이스 설계 (24개 테이블)"),
     ("table", ["군", "테이블"],
      [["지역·단지", "regions, apartment_complexes, apartments, infrastructure"],
       ["거래", "transaction_history(실거래), rental_history(전월세), properties(호가), property_images"],
       ["통계·AI", "regional_statistics, price_predictions, model_versions, recommendation_history, analysis_reports"],
       ["회원·관리", "users, user_preferences, admin_users, favorite_properties, price_alerts, notifications"],
       ["운영", "data_sources, data_collection_logs, audit_logs, search_logs, inquiries"]],
      ["c", "l"]),
     ("ul", ["실거래와 호가를 테이블부터 분리하고 source(molit/sample)로 실데이터·샘플을 구분",
             "source_key(sha1 해시) UNIQUE로 동일 거래 중복 적재 방지, 해제 거래 처리",
             "시계열 인덱스(complex_id·deal_date), 월별 집계 테이블(regional_statistics)"]),
     ("h1", "3. API 설계 (76개 엔드포인트)"),
     ("table", ["라우터", "주요 기능"],
      [["auth / me", "회원가입·로그인(JWT)·OAuth·테스트 계정 / 선호 조건·관심·알림·마이페이지"],
       ["apartments", "통합 검색·필터·정렬·상세·주변·평형 비교"],
       ["market", "시장 KPI·추이·히트맵·지역 비교·급등락"],
       ["ai", "가격 예측·적정가·맞춤 추천·페르소나 프리셋"],
       ["reports", "AI 리포트 목록·상세·자연어 Q&A"],
       ["admin", "대시보드·회원·매물·수집 관제·모델·감사 로그(테스트 관리자 GET 전용)"],
       ["ws", "가격 알림 등 실시간 푸시(WebSocket 허브)"]],
      ["c", "l"]),
     ("h1", "4. 권한 모델"),
     ("table", ["권한", "설명"],
      [["user", "일반 회원 — 체험·이메일 가입, 전 기능 이용"],
       ["test_admin", "테스트 관리자 — 관리자 화면 전체 조회, 쓰기는 서버 403·개인정보 마스킹"],
       ["admin", "정식 관리자 — 전체 CRUD(별도 계정으로 발급)"]],
      ["c", "l"]),
     ("h1", "5. 화면 설계"),
     ("ul", ["디자인 시스템: 12컬럼 그리드·8px 스페이싱·SUIT+Pretendard·의미 색상(상승·하락·보합·추천·주의)",
             "GNB 6종·모바일 드로어·보호 라우트(로그인 후 복귀), 14개 화면 명세(화면 설계서 참조)"]),
     ("h1", "6. AI 모델 설계"),
     ("ul", ["가격 예측: HistGradientBoosting + 분위수 회귀, 시간 기준 holdout(데이터 누수 방지), 지역 시세지수·단지 프리미엄 평활 인코딩",
             "맞춤 추천: 조건 수집→필터→예산·지역→입지·인프라→가격 경쟁력→가중치→점수→Top K",
             "이상 거래 탐지: 지역·평형 대비 편차 + 최소 편차 조건(오탐 방지)"]),
     ("h1", "7. 산출물 목록"),
     ("ul", ["시스템 아키텍처 설계서 · 데이터베이스 설계서 · 화면 설계서 · AI 모델 설계서(초기) · API 명세서(초기)",
             "프로젝트 진행일지 2단계(HWPX)"])],
    [("p", "본 산출물은 aptpick 프로젝트 3단계(구현)의 산출 내용을 정리한 문서입니다. 기간: 2026.11.30 ~ 12.09."),
     ("h1", "1. 백엔드 구현"),
     ("ul", ["FastAPI 76개 엔드포인트 — 인증(JWT·OAuth 흐름)·검색·지도·시장 통계·예측·추천·관리자",
             "보안: PBKDF2 해시·Rate Limit·CORS 제한·보안 헤더·개인정보 마스킹·감사 로그",
             "테스트 관리자 읽기 전용 미들웨어(쓰기 403, 최종 방어선)·WebSocket 알림 허브",
             "TiDB Cloud 자동 스키마·SQLite 로컬 대체·pool_pre_ping·pool_recycle=300"]),
     ("h1", "2. 프런트엔드 구현"),
     ("ul", ["React 19·Vite·Tailwind v4 — 14개 화면, 12컬럼 반응형, 모바일 드로어",
             "Living Editorial 디자인 시스템 적용(웜 아이보리·잉크·클레이 팔레트)",
             "Life Pick 페르소나 추천(?persona= 프리셋·라이프 태그 80점 이상 표시)",
             "Netlify 데모용 브라우저 Mock 서버(백엔드 스냅샷 기반, 서버 없이 시연)"]),
     ("h1", "3. 데이터·AI 구현"),
     ("ul", ["샘플 시드 + 국토부 수집기(응답 검증·정규화·중복 제거·수집 이력 로깅)",
             "가격 예측 학습·평가 스크립트(ai/price_prediction), 추천 평가(ai/recommendation)",
             "이상 거래 탐지(ai/anomaly_detection), 리포트 규칙 기반 생성·수치 자동 대조"]),
     ("h1", "4. 테스트 결과"),
     ("table", ["구분", "내용", "결과"],
      [["백엔드", "pytest — API·권한(테스트 관리자 403)·미들웨어", "통과"],
       ["AI", "pytest — 피처·평가·이상치 파이프라인", "통과"],
       ["프런트", "빌드 + Playwright 화면 점검(데스크톱·모바일)", "통과(콘솔 오류 0)"]],
      ["c", "l", "c"]),
     ("h1", "5. 모델 성능 (가상 샘플 데이터 기준)"),
     ("table", ["모델", "지표", "값"],
      [["가격 예측", "MAE / MAPE", "4,263.7만원 / 3.26%"],
       ["가격 예측", "80% 예측구간 포함률(보정 후)", "81.1%"],
       ["맞춤 추천", "NDCG@10 (무작위 대비)", "0.735 (무작위 0.454)"],
       ["이상치 탐지", "정밀도(개선 후)", "0.65 (개선 전 0.13)"]],
      ["c", "l", "r"]),
     ("cap", "※ 위 수치는 모두 가상 샘플 데이터 기준입니다. 실거래 적재 후 재평가가 필요합니다."),
     ("h1", "6. 산출물 목록"),
     ("ul", ["backend/ · frontend/ · ai/ 전체 소스, 테스트 코드", "API 명세서(갱신) · AI 모델 설계서 및 성능 평가서",
             "데이터 수집 및 분석 보고서 · 프로젝트 진행일지 3단계(HWPX)"])],
    [("p", "본 산출물은 aptpick 프로젝트 4단계(배포)의 산출 내용을 정리한 문서입니다. 기간: 2026.12.10 ~ 12.17."),
     ("h1", "1. 배포 구성"),
     ("table", ["대상", "주소", "방식"],
      [["데모(Mock)", "aptpick.netlify.app", "Netlify Git 연동, 브라우저 Mock(가상 샘플 데이터)"],
       ["운영 프런트", "aptpick.onrender.com", "Render Static Site, 실제 API 통신"],
       ["API", "aptpick-api.onrender.com(/docs)", "Render Web Service, Docker 런타임"],
       ["포트폴리오", "fsclass-n.github.io/aptpick", "GitHub Pages(아파트 콘셉트, 영상·온라인 발표)"],
       ["AWS", "aptpick.duckdns.org", "EC2·Nginx·Certbot — 구성 예정(Secrets 미등록)"]],
      ["c", "l", "l"]),
     ("h1", "2. CI/CD"),
     ("ul", ["GitHub Actions 3종(deploy-backend·frontend·aws) — Deploy Hook 미사용, Git 연동",
             "경로별 조건부 배포, Render는 CI 통과 커밋만 배포(checksPass)",
             "AWS는 Secrets 미설정 시 단계 건너뜀, EC2 부트스트랩·SSL·롤백 스크립트 준비"]),
     ("h1", "3. 발표·홍보 산출물"),
     ("ul", ["발표자료 PPTX 16장 — 발표 대본 노트·QR(포트폴리오·GitHub·데모)·실제 화면 캡처",
             "10분 발표·시연 영상(합성 음성·자막·챕터) + 3분·60초 하이라이트",
             "GitHub Pages 포트폴리오 — 같은 자리 재생, 챕터 이동, 준공 검사(정직성) 보드",
             "온라인 발표 화면 present.html — 키보드 넘김·전체 화면·노트·발표자 보기·PPTX 내려받기"]),
     ("h1", "4. 산출물 목록"),
     ("ul", ["render.yaml · netlify.toml · docker-compose.yml · deploy/ 스크립트 · .github/workflows",
             "docs/프로젝트_발표자료.pptx · docs/video/ 영상·썸네일·자막 · index.html · present.html",
             "프로젝트 진행일지 4단계(HWPX)"])],
    [("p", "본 산출물은 aptpick 프로젝트 5단계(피드백)의 산출 내용을 정리한 문서입니다. 기간: 2026.12.18 ~ 12.21."),
     ("h1", "1. 평가 기반 개선 내역"),
     ("table", ["항목", "개선 전", "개선 후", "조치"],
      [["이상 거래 정밀도", "0.13", "0.65", "층 편차 오탐 분석 → 최소 편차 조건 추가"],
       ["예측구간 포함률(80%)", "67.6%", "81.1%", "분할 등각 배율 보정 적용"],
       ["추천 NDCG@10", "0.454(무작위)", "0.735", "조건 가중치 모델·오프라인 평가"]],
      ["l", "c", "c", "l"]),
     ("cap", "※ 모든 수치는 가상 샘플 데이터 기준입니다."),
     ("h1", "2. 트러블슈팅"),
     ("ul", ["데이터 누수: 미래 정보가 피처에 섞이지 않게 시간 기준 holdout으로 분리",
             "이상치 오탐: 층별 편차가 큰 정상 거래를 이상치로 보던 문제 → 최소 편차 조건으로 완화",
             "예측구간 미달: 포함률 67.6%에서 분할 등각 배율 보정으로 81.1% 달성",
             "Mock 동기화: 백엔드 권한 규칙을 브라우저 Mock에도 동일 적용하지 않으면 데모가 어긋남"]),
     ("h1", "3. 회고"),
     ("ul", ["숫자는 출처와 함께 — 기준일·출처 표기가 신뢰의 출발점",
             "AI는 측정한 만큼만 — 샘플 기준 수치는 샘플 기준임을 명시",
             "권한의 최종 방어선은 서버 — 화면 비활성은 UX, 서버 403이 실제 보안"]),
     ("h1", "4. 미해결·로드맵"),
     ("ul", ["DATA_GO_KR_API_KEY 발급 후 실거래 적재·모델 재평가(실데이터 전환)",
             "Gemini API 키 연동(AI 리포트 본문 생성), OAuth Client ID·리디렉션 등록",
             "AWS EC2 Secrets 등록 후 aptpick.duckdns.org 배포, Kakao 지도·POI 연동"]),
     ("h1", "5. 최종 산출물 목록"),
     ("table", ["분류", "파일"],
      [["문서", "요구사항 정의서·화면/시스템/DB/AI 설계서·API 명세서·데이터 보고서(md+hwpx+pdf)"],
       ["발표", "프로젝트_발표자료.pptx(16장) · 온라인 발표 화면(present.html)"],
       ["영상", "10분 본편 · 3분/60초 하이라이트 · 자막(srt/vtt) · 썸네일"],
       ["포트폴리오", "GitHub Pages index.html(영상·챕터·정직성 보드)"],
       ["코드", "backend · frontend · ai · deploy · CI 워크플로(GitHub main)"]],
      ["c", "l"]),
     ("cap", "작성: aptpick 팀 (박미금 · 김모란 · 이오리 · 홍기흥)")],
]

XMLNS = ('xmlns:ha="http://www.hancom.co.kr/hwpml/2011/app" xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" '
         'xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" xmlns:hc="http://www.hancom.co.kr/hwpml/2011/core" '
         'xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head"')


def esc(s):
    return html.escape(s, quote=False)


def P(text, cp=0, pp=0):
    return f'<hp:p id="0" paraPrIDRef="{pp}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0"><hp:run charPrIDRef="{cp}"><hp:t>{esc(text)}</hp:t></hp:run></hp:p>'


def paras(lines, cp=0, pp=0):
    return "".join(P(t, cp, pp) for t in lines)


def cell(txt_lines, col, row, colspan, w, h, bf="3", cp="0", pp="0"):
    return (f'<hp:tc name="" header="0" hasMargin="0" protect="0" editable="0" dirty="0" borderFillIDRef="{bf}">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" linkListNextIDRef="0" '
            f'textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">{paras(txt_lines, cp, pp)}</hp:subList>'
            f'<hp:cellAddr colAddr="{col}" rowAddr="{row}"/><hp:cellSpan colSpan="{colspan}" rowSpan="1"/>'
            f'<hp:cellSz width="{w}" height="{h}"/><hp:cellMargin left="709" right="709" top="709" bottom="709"/></hp:tc>')


def table_block(headers, rows, aligns, widths):
    """aligns: c/l/r per column → paraPr 1(가운데)/0(좌)/4(우)"""
    pmap = {"c": "1", "l": "0", "r": "4"}
    total = sum(widths)
    out = [f'<hp:tbl id="0" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" '
           f'dropcapstyle="None" pageBreak="CELL" repeatHeader="1" rowCnt="{len(rows) + 1}" colCnt="{len(headers)}" '
           f'cellSpacing="0" borderFillIDRef="3" noAdjust="0"><hp:sz width="{total}" widthRelTo="ABSOLUTE" height="2000" '
           f'heightRelTo="ABSOLUTE" protect="0"/><hp:pos treatAsChar="0" affectLSpacing="0" flowWithText="1" allowOverlap="0" '
           f'holdAnchorAndSO="0" vertRelTo="PARA" horzRelTo="COLUMN" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
           f'<hp:outMargin left="0" right="0" top="0" bottom="0"/><hp:inMargin left="709" right="709" top="709" bottom="709"/>']
    out.append("<hp:tr>" + "".join(
        cell([h], i, 0, 1, widths[i], 2200, bf="5", cp="1", pp="1") for i, h in enumerate(headers)) + "</hp:tr>")
    for ri, row in enumerate(rows, 1):
        out.append("<hp:tr>" + "".join(
            cell(v.split("\n"), i, ri, 1, widths[i], 2200, bf="3", cp="0", pp=pmap[aligns[i]])
            for i, v in enumerate(row)) + "</hp:tr>")
    out.append("</hp:tbl>")
    return "".join(out)


def para_table(inner):
    return f'<hp:p id="0" paraPrIDRef="0" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0"><hp:run charPrIDRef="0">{inner}</hp:run></hp:p>'


def body_xml(blocks):
    """blocks → hp:p 시퀀스. 스타일: title cp4/pp6, h1 cp5/pp7, h2 cp6/pp8, h3 cp7/pp9, p cp0/pp10, cap cp8/pp11"""
    out = []
    for b in blocks:
        kind = b[0]
        if kind == "title":
            out.append(P(b[1], "4", "6"))
        elif kind == "h1":
            out.append(P(b[1], "5", "7"))
        elif kind == "h2":
            out.append(P(b[1], "6", "8"))
        elif kind == "h3":
            out.append(P(b[1], "7", "9"))
        elif kind == "p":
            out.append(P(b[1], "0", "10"))
        elif kind == "ul":
            out += [P("• " + t, "0", "10") for t in b[1]]
        elif kind == "cap":
            out.append(P(b[1], "8", "11"))
        elif kind == "table":
            widths = b[4] if len(b) > 4 else None
            out.append(para_table(table_block(b[1], b[2], b[3], widths or [int(51024 / len(b[1]))] * len(b[1]))))
            out.append(P("", "8", "11"))  # 표 아래 여백
        elif kind == "gap":
            out.append(P("", "8", "11"))
    return "".join(out)


def header_xml():
    """템플릿(j1) 스타일에 신규 charPr/paraPr/borderFill 추가. charPr 4~8, paraPr 5~11."""
    x = open(WORK / "j1" / "Contents" / "header.xml", encoding="utf-8").read()
    cp_t = ('<hh:charPr id="{i}" height="{h}" textColor="{c}" shadeColor="none" useFontSpace="0" useKerning="0" symMark="NONE" borderFillIDRef="2">'
            '<hh:fontRef hangul="0" latin="0" hanja="0" japanese="0" other="0" symbol="0" user="0"/>'
            '<hh:ratio hangul="100" latin="100" hanja="100" japanese="100" other="100" symbol="100" user="100"/>'
            '<hh:spacing hangul="0" latin="0" hanja="0" japanese="0" other="0" symbol="0" user="0"/>'
            '<hh:relSz hangul="100" latin="100" hanja="100" japanese="100" other="100" symbol="100" user="100"/>'
            '<hh:offset hangul="0" latin="0" hanja="0" japanese="0" other="0" symbol="0" user="0"/>{b}<hh:strikeout shape="3D" color="#000000"/></hh:charPr>')
    cps = "".join(cp_t.format(i=i, h=h, c=c, b=b) for i, h, c, b in [
        (4, 2000, "#1A1816", "<hh:bold/>"), (5, 1500, "#A9522C", "<hh:bold/>"), (6, 1250, "#1A1816", "<hh:bold/>"),
        (7, 1100, "#1A1816", "<hh:bold/>"), (8, 900, "#6B635C", "")])
    pp_t = ('<hh:paraPr id="{i}" tabPrIDRef="0" condense="0" fontLineHeight="0" snapToGrid="1" suppressLineNumbers="0" checked="0">'
            '<hh:align horizontal="{a}" vertical="BASELINE"/><hh:heading type="NONE" idRef="0" level="0"/>'
            '<hh:breakSetting breakLatinWord="KEEP_WORD" breakNonLatinWord="KEEP_WORD" widowOrphan="0" keepWithNext="0" keepLines="0" pageBreakBefore="0" lineWrap="BREAK"/>'
            '<hh:autoSpacing eAsianEng="0" eAsianNum="0"/>'
            '<hh:margin><hc:intent value="0" unit="HWPUNIT"/><hc:left value="0" unit="HWPUNIT"/><hc:right value="0" unit="HWPUNIT"/>'
            '<hc:prev value="{pv}" unit="HWPUNIT"/><hc:next value="{nv}" unit="HWPUNIT"/></hh:margin>'
            '<hh:lineSpacing type="PERCENT" value="{ls}" unit="HWPUNIT"/>'
            '<hh:border borderFillIDRef="2" offsetLeft="0" offsetRight="0" offsetTop="0" offsetBottom="0" connect="0" ignoreMargin="0"/></hh:paraPr>')
    pps = "".join(pp_t.format(i=i, a=a, pv=pv, nv=nv, ls=ls) for i, a, pv, nv, ls in [
        (5, "CENTER", 0, 1700, 130),   # title
        (6, "LEFT", 1700, 709, 160),   # h1
        (7, "LEFT", 1134, 567, 160),   # h2
        (8, "LEFT", 850, 283, 160),    # h3
        (9, "JUSTIFY", 0, 400, 160),   # body
        (10, "LEFT", 283, 142, 160),   # bullet
        (11, "LEFT", 0, 283, 130)])    # caption
    x = x.replace("</hh:charProperties>", cps + "</hh:charProperties>")
    x = x.replace("</hh:paraProperties>", pps + "</hh:paraProperties>")
    return x


# 스타일 매핑 정정: title pp6→위 정의에서 5가 title. 아래에서 실제 사용 id 정리:
# charPr: 4 title(20pt) 5 h1(15pt clay) 6 h2(12.5pt) 7 h3(11pt) 8 caption(9pt gray)
# paraPr: 5 title-center, 6 h1, 7 h2, 8 h3, 9 body, 10 bullet, 11 caption
BODY_PP = {"title": "5", "h1": "6", "h2": "7", "h3": "8", "p": "9", "ul": "10", "cap": "11"}
BODY_CP = {"title": "4", "h1": "5", "h2": "6", "h3": "7", "p": "0", "ul": "0", "cap": "8"}


def body_xml2(blocks):
    out = []
    for b in blocks:
        k = b[0]
        if k == "table":
            widths = b[4] if len(b) > 4 else [int(51024 / len(b[1]))] * len(b[1])
            out.append(para_table(table_block(b[1], b[2], b[3], widths)))
            out.append(P("", "8", "11"))
        elif k == "ul":
            out += [P("• " + t, BODY_CP[k], BODY_PP[k]) for t in b[1]]
        elif k == "gap":
            out.append(P("", "8", "11"))
        else:
            out.append(P(b[1], BODY_CP[k], BODY_PP[k]))
    return "".join(out)


def rezip(src, dst, files):
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        names = zin.namelist()
        for n in ["mimetype"] + [x for x in names if x != "mimetype"]:
            if n.startswith("Preview"):
                continue
            data = files.get(n, zin.read(n))
            if n == "mimetype":
                zout.writestr(n, data, compress_type=zipfile.ZIP_STORED)
            else:
                zout.writestr(n, data)


def fill_log(src, dst, cells):
    d = WORK / "log_tmp"
    shutil.rmtree(d, ignore_errors=True)
    with zipfile.ZipFile(src) as z:
        z.extractall(d)
    x = (d / "Contents" / "section0.xml").read_text(encoding="utf-8")
    tcs = re.findall(r'<hp:tc\b[^>]*>.*?</hp:tc>', x, re.S)
    label_of = {v: k for k, v in LOG_CELL.items()}
    for label, idx in LOG_CELL.items():
        tc = tcs[idx]
        key = {"미해결사항및과제": "미해결사항및과제"}.get(label, label)
        lines = cells.get(key) or cells.get(label) or ["-"]
        if isinstance(lines, str):
            lines = [lines]
        newp = paras(lines, "0", "2")
        ntc = re.sub(r'<hp:p\b[^>]*>.*?</hp:p>', newp, tc, count=1, flags=re.S)
        x = x.replace(tc, ntc, 1)
    (d / "Contents" / "section0.xml").write_text(x, encoding="utf-8")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for f in sorted(d.rglob("*")):
            if f.is_file():
                rel = f.relative_to(d).as_posix()
                zout.write(f, rel, compress_type=zipfile.ZIP_STORED if rel == "mimetype" else zipfile.ZIP_DEFLATED)


def build_deliverable(src, dst, title, blocks):
    d = WORK / "del_tmp"
    shutil.rmtree(d, ignore_errors=True)
    with zipfile.ZipFile(src) as z:
        z.extractall(d)
    x = (d / "Contents" / "section0.xml").read_text(encoding="utf-8")
    first = x[: x.index("</hp:p>") + len("</hp:p>")]  # secPr 문단 유지
    body = first + body_xml2(blocks) + "</hs:sec>"
    (d / "Contents" / "section0.xml").write_text(body, encoding="utf-8")
    (d / "Contents" / "header.xml").write_text(header_xml(), encoding="utf-8")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for f in sorted(d.rglob("*")):
            if f.is_file() and "Preview" not in f.parts:
                rel = f.relative_to(d).as_posix()
                zout.write(f, rel, compress_type=zipfile.ZIP_STORED if rel == "mimetype" else zipfile.ZIP_DEFLATED)


# ---------- HTML/PDF ----------
CSS = """
@page{size:A4;margin:20mm 16mm}
body{font-family:'Malgun Gothic',sans-serif;color:#1a1816;line-height:1.6;font-size:10.5pt}
h1.t{font-size:20pt;text-align:center;margin:0 0 14pt;font-weight:800}
.meta{font-size:9.5pt;color:#6b635c;text-align:right;margin-bottom:16pt}
h2{font-size:15pt;color:#a9522c;margin:14pt 0 5pt;border-bottom:1.2px solid #e6dfd4;padding-bottom:3pt}
h3{font-size:12.5pt;margin:9pt 0 3pt}
h4{font-size:11pt;margin:7pt 0 2pt}
p{margin:0 0 4pt}
ul{margin:0 0 6pt;padding-left:16pt}li{margin-bottom:2.5pt}
table{width:100%;border-collapse:collapse;margin:2pt 0 6pt;font-size:10pt}
th{background:#ededed;border:.7px solid #999;padding:2.5mm 2.8mm;text-align:center;font-weight:700}
td{border:.7px solid #999;padding:2.5mm 2.8mm;vertical-align:top}
.c{text-align:center}.r{text-align:right}
.cap{font-size:9pt;color:#6b635c;margin:8pt 0}
.log td.lab{background:#ededed;font-weight:700;width:16%;text-align:center}
.log td{width:34%}
"""


def html_doc(title, meta, inner):
    return f"<!doctype html><html lang=ko><head><meta charset=utf-8><style>{CSS}</style></head><body><h1 class=t>{esc(title)}</h1><div class=meta>{esc(meta)}</div>{inner}</body></html>"


def blocks_to_html(blocks):
    out = []
    for b in blocks:
        k = b[0]
        if k == "h1":
            out.append(f"<h2>{esc(b[1])}</h2>")
        elif k == "h2":
            out.append(f"<h3>{esc(b[1])}</h3>")
        elif k == "h3":
            out.append(f"<h4>{esc(b[1])}</h4>")
        elif k == "p":
            out.append(f"<p>{esc(b[1])}</p>")
        elif k == "ul":
            out.append("<ul>" + "".join(f"<li>{esc(t)}</li>" for t in b[1]) + "</ul>")
        elif k == "cap":
            out.append(f"<p class=cap>{esc(b[1])}</p>")
        elif k == "table":
            aligns = b[3]
            out.append("<table><tr>" + "".join(f"<th>{esc(h)}</th>" for h in b[1]) + "</tr>" +
                       "".join("<tr>" + "".join(f"<td class={a}>{esc(str(v)).replace(chr(10),'<br>')}</td>" for a, v in zip(aligns, row)) + "</tr>" for row in b[2]) + "</table>")
    return "".join(out)


def log_to_html(stage_no, stage_name, cells):
    meta = {"기간": ["2026년 11월 23일(월) ~ 11월 24일(화)", "2026년 11월 25일(수) ~ 11월 27일(금)", "2026년 11월 30일(월) ~ 12월 09일(수)",
                    "2026년 12월 10일(목) ~ 12월 17일(목)", "2026년 12월 18일(금) ~ 12월 21일(월)"][stage_no - 1], "조": "3 조"}
    rows = [("기간", meta["기간"]), ("조", meta["조"]), ("주제", cells["주제"]), ("팀원", cells["팀원"])]
    body = "<table class=log>" + "".join(f"<tr><td class=lab>{k}</td><td colspan=3>{esc(v)}</td></tr>" for k, v in rows)
    for k in ["수행과제", "도달목표", "지시사항", "수행사항", "미수행사항", "수행결과", "마감회의", "문제점", "미해결사항및과제", "차기주제"]:
        v = cells[k]
        if isinstance(v, list):
            v = "<br>".join("· " + t for t in v)
        body += f"<tr><td class=lab>{k}</td><td colspan=3>{v}</td></tr>"
    body += f'<tr><td class=lab>보 고 자</td><td colspan=3>조휘일 (서명)</td></tr></table>'
    return html_doc(f"Final-Project 진행일지 — {stage_no}단계 ({stage_name})", "[K-Digital] 심화_생성형 AI와 AWS 클라우드를 활용한 풀스택 & 자동화 실무 개발", body)


def edge_pdf(html_path, pdf_path):
    edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    if not Path(edge).exists():
        edge = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
    subprocess.run([edge, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}", f"file:///{html_path}"], check=True, capture_output=True)


def md_to_html(text):
    """아주 단순한 md→html (표·헤더·리스트·코드펜스)."""
    out, incode, intable, inul = [], False, False, False

    def endb():
        nonlocal intable, inul
        if intable:
            out.append("</table>")
        if inul:
            out.append("</ul>")
        intable = inul = False

    for line in text.splitlines():
        if line.strip().startswith("```"):
            if incode:
                out.append("</pre>")
                incode = False
            else:
                endb(); out.append("<pre style='background:#f4f1ec;padding:8pt;font-size:9pt'>")
                incode = True
            continue
        if incode:
            out.append(esc(line))
            continue
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells_l = [c.strip() for c in s[1:-1].split("|")]
            if set(s) <= set("|-: "):
                continue
            if not intable:
                endb(); out.append("<table>"); intable = True
                out.append("<tr>" + "".join(f"<th>{esc(c)}</th>" for c in cells_l) + "</tr>")
            else:
                out.append("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in cells_l) + "</tr>")
            continue
        endb()
        if s.startswith("#"):
            lv = len(s) - len(s.lstrip("#"))
            tag = {1: "h2", 2: "h3", 3: "h4"}.get(lv, "h4")
            if lv == 1:
                continue
            out.append(f"<{tag}>{esc(s.lstrip('#').strip())}</{tag}>")
        elif s.startswith("> "):
            out.append(f"<p class=cap>{esc(s[2:])}</p>")
        elif s.startswith("- ") or s.startswith("* "):
            if not inul:
                out.append("<ul>"); inul = True
            out.append(f"<li>{esc(s[2:])}</li>")
        elif s == "":
            pass
        else:
            out.append(f"<p>{esc(s)}</p>")
    endb()
    if incode:
        out.append("</pre>")
    return "".join(out)


def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    for i in range(5):
        with zipfile.ZipFile(LOG_SRC[i]) as z:
            z.extractall(WORK / f"j{i+1}")
        with zipfile.ZipFile(DEL_SRC[i]) as z:
            z.extractall(WORK / f"s{i+1}")
    made = []
    for i, (name, cells) in enumerate(zip(STAGES, LOGS), 1):
        out = LOG_DIR / f"프로젝트_진행일지_{i}단계_{name}.hwpx"
        fill_log(LOG_SRC[i - 1], out, cells)
        made.append(out)
    for i, (name, blocks) in enumerate(zip(STAGES, DOCS), 1):
        out = OUT_DIR / f"0{i}_{name}_산출물.hwpx"
        build_deliverable(DEL_SRC[i - 1], out, name, blocks)
        made.append(out)
    print("hwpx:", [m.name for m in made])

    # PDF — 진행일지/단계 산출물
    for i, (name, cells) in enumerate(zip(STAGES, LOGS), 1):
        h = WORK / f"log{i}.html"
        h.write_text(log_to_html(i, name, cells), encoding="utf-8")
        edge_pdf(h, PDF_DIR / f"프로젝트_진행일지_{i}단계_{name}.pdf")
    for i, (name, blocks) in enumerate(zip(STAGES, DOCS), 1):
        h = WORK / f"doc{i}.html"
        h.write_text(html_doc(f"0{i} {name} 산출물", "aptpick — 데이터로 분석하고, AI로 찾는 나에게 맞는 부동산", blocks_to_html(blocks)), encoding="utf-8")
        edge_pdf(h, PDF_DIR / f"0{i}_{name}_산출물.pdf")

    # PDF — 기존 md 산출물 + 발표자료
    for md in sorted((ROOT / "docs" / "산출물").glob("*.md")):
        h = WORK / (md.stem + ".html")
        h.write_text(html_doc(md.stem.replace("_", " "), "aptpick 산출물", md_to_html(md.read_text(encoding="utf-8"))), encoding="utf-8")
        edge_pdf(h, PDF_DIR / (md.stem + ".pdf"))
    print("pdf done")


if __name__ == "__main__":
    main()
