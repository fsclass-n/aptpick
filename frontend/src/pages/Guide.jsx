import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight, BadgeCheck, Brain, ChartLine, ChevronDown, CircleQuestionMark,
  Database, DownloadCloud, Eye, GraduationCap, Heart, Layers, MapPin, Play,
  Rocket, Search, ShieldCheck, TriangleAlert,
} from 'lucide-react'
import { Card, PageHeader } from '../components/ui'
import { LINKS } from '../utils/config'
import { PERSONAS } from '../utils/lifestyle'

const QUICK_STEPS = [
  {
    image: '/images/guide/login.webp',
    alt: '로그인 화면 — 체험용 계정 패널',
    title: '체험 계정으로 로그인',
    body: '회원가입 없이 바로 둘러볼 수 있습니다. 로그인 페이지 아래 "체험용 계정으로 둘러보기"에서 "테스트 사용자"를 누르면 바로 로그인됩니다.',
    points: ['체험 계정: 테스트 사용자 (클릭 한 번으로 로그인)', '테스트 관리자는 관리자 화면 전체를 조회 (읽기 전용)', '직접 회원가입하면 관심 매물·가격 알림 저장'],
  },
  {
    image: '/images/guide/search.webp',
    alt: '아파트 찾기 화면 — 검색 필터와 매물 카드',
    title: '조건으로 아파트 찾기',
    body: '지역·거래 유형·가격·면적으로 등록 매물을 검색하고, "실거래가" 탭으로 국토교통부 신고 기준 계약가를 함께 조회합니다. "지도로 보기"에서 위치와 인프라를 지도 위에서 확인합니다.',
    points: ['등록 매물은 판매자의 "호가", 실거래가와 구분 표시', '지역·거래 유형·가격·면적·준공연도 필터', '지도에서 단지 위치와 지하철·학교 등 인프라 확인'],
  },
  {
    image: '/images/guide/recommend.webp',
    alt: 'Life Pick 추천 화면 — 라이프스타일 선택과 추천 점수',
    title: 'Life Pick으로 맞춤 추천',
    body: '신혼부부·아이 키우는 가족·1인 직장인 등 라이프스타일을 고르면 조건이 자동으로 채워지고, 매물별 추천 점수와 "왜 이 집인지" 근거를 보여 줍니다.',
    points: ['라이프스타일 6종 — 클릭 한 번에 조건 자동 입력', '추천 점수와 함께 항목별 근거를 공개', '예산·면적·교통·학군·인프라 가중치 직접 조절'],
  },
  {
    image: '/images/guide/market.webp',
    alt: '시장 분석 화면 — 지역별 상승·하락 히트맵',
    title: '시장 분석과 AI 예측',
    body: '지역별 상승·하락 히트맵과 평당가·거래량·전세가율 추이로 시장 흐름을 읽고, AI 가격 예측에서는 예측 구간과 이상 매물까지 확인합니다.',
    points: ['지역별 상승·하락 히트맵 (최근 12개월)', 'AI 가격 예측 — 추정가와 예측 구간 함께 표시', '시세 대비 이상 매물 탐지 결과'],
  },
]

const PIPELINE = [
  { icon: DownloadCloud, label: '데이터 수집', desc: '국토교통부 실거래가 · 등록 매물' },
  { icon: Database, label: '전처리 · 검증', desc: '단위·코드 정규화 · 이상치 처리' },
  { icon: ChartLine, label: '지역 통계', desc: '평당가 · 거래량 · 전세가율' },
  { icon: Brain, label: 'AI 분석', desc: '가격 예측 · Life Pick 스코어링' },
  { icon: BadgeCheck, label: '근거와 함께 제공', desc: '점수 · 근거 · 출처 · 기준일 표시' },
]

const TECH_HIGHLIGHTS = [
  {
    icon: BadgeCheck,
    title: '정직한 데이터 표기',
    body: '매물 카드의 큰 가격은 등록자의 "호가", 실거래가는 국토교통부 신고 기준으로 명확히 구분합니다. 데모의 가상 샘플 데이터에는 항상 배지를 붙이고, AI 결과에는 기준일과 한계를 함께 표시합니다.',
  },
  {
    icon: Heart,
    title: '점수와 근거를 공개하는 추천',
    body: 'Life Pick은 블랙박스 추천이 아닙니다. 예산 적합도·교통 접근성·학군·생활 인프라 등 항목별 점수와 추천 근거를 매물마다 공개해, 사용자가 판단을 검증할 수 있습니다.',
  },
  {
    icon: ShieldCheck,
    title: '3단계 권한 모델',
    body: '일반 사용자·테스트 관리자·운영 관리자로 권한을 나누고, 테스트 관리자의 쓰기 요청은 서버 미들웨어에서 403으로 차단합니다. 관리자 화면의 개인정보는 마스킹됩니다.',
  },
  {
    icon: Layers,
    title: '풀스택 단일 저장소 + Mock 모드',
    body: 'React 프런트엔드, FastAPI 백엔드, AI 모듈, 배포 설정까지 한 저장소. 브라우저 Mock 모드로 백엔드 없이도 전체 화면을 시연할 수 있고, Mock도 실제 API와 같은 규칙을 따릅니다.',
  },
  {
    icon: Rocket,
    title: 'CI/CD 자동 배포',
    body: 'main 푸시 한 번에 테스트·빌드 후 Render·Netlify·AWS EC2로 배포됩니다. 배포 상태는 GitHub Actions의 health 잡이 주기적으로 확인합니다.',
  },
  {
    icon: MapPin,
    title: '지도 기반 탐색',
    body: 'Leaflet 지도 위에 단지 가격 마커와 지하철·학교·병원 등 인프라 레이어를 겹쳐 보여 줍니다. 위치와 생활권을 화면에서 바로 비교할 수 있습니다.',
  },
]

const FAQS = [
  {
    q: '설치 없이 바로 써볼 수 있나요?',
    a: '네, 웹 서비스입니다. 로그인 페이지에서 "테스트 사용자" 버튼을 누르면 회원가입 없이 모든 기능을 체험할 수 있습니다. Netlify 데모는 로그인 없이도 화면을 둘러볼 수 있습니다.',
  },
  {
    q: '화면에 보이는 가격은 실제 매물인가요?',
    a: '매물 카드의 큰 가격은 등록자의 희망가인 "호가"이고, "실거래가"는 국토교통부 신고 기준의 실제 계약가입니다. Netlify 데모와 시연 환경의 수치는 가상 샘플 데이터로, 화면에 배지로 표시되어 있습니다.',
  },
  {
    q: '첫 접속이 가끔 느린 이유는?',
    a: '시연 서버는 무료 티어에서 동작해, 사용이 없으면 잠들었다가 첫 요청에서 깨어나느라 수십 초 걸릴 수 있습니다. 한 번 깨어난 뒤에는 정상 속도로 동작합니다.',
  },
  {
    q: '테스트 관리자는 왜 수정이 안 되나요?',
    a: '관리자 화면을 안전하게 둘러볼 수 있도록 읽기 전용으로 설계했습니다. 조회는 모두 가능하지만 쓰기 요청은 서버에서 차단되고, 회원 개인정보는 마스킹되어 보입니다.',
  },
  {
    q: '이 프로젝트의 코드를 볼 수 있나요?',
    a: 'GitHub에 전체 소스가 공개되어 있습니다. 프런트엔드·백엔드·AI 모듈·CI/CD 파이프라인과 설계·테스트 산출물 문서까지 함께 들어 있습니다.',
  },
]

function VideoSection() {
  const [playing, setPlaying] = useState(false)
  return (
    <section id="video" className="scroll-mt-24">
      <Card className="overflow-hidden p-0!">
        {playing ? (
          <video className="aspect-video w-full bg-navy-900" src="/video/guide-highlight.mp4" controls autoPlay playsInline />
        ) : (
          <button type="button" onClick={() => setPlaying(true)} className="group relative block aspect-video w-full" aria-label="데모 영상 재생">
            <img src="/video/guide-poster.jpg" alt="aptpick 데모 영상 미리보기" className="size-full object-cover" loading="lazy" />
            <span className="absolute inset-0 flex items-center justify-center bg-navy-950/30 transition group-hover:bg-navy-950/40">
              <span className="flex size-20 items-center justify-center rounded-full bg-brand-500 text-2xl text-white shadow-2xl transition group-hover:scale-110">
                <Play size={30} className="ml-1" fill="currentColor" />
              </span>
            </span>
          </button>
        )}
      </Card>
      <p className="caption mt-3 text-center">
        3분 하이라이트 영상 — 검색부터 Life Pick 추천까지 실제 동작을 녹화했습니다. 재생 버튼을 누를 때만 영상을 받아옵니다.
      </p>
    </section>
  )
}

function StepCard({ step, index }) {
  const even = index % 2 === 0
  return (
    <div className={`flex flex-col gap-6 lg:items-center lg:gap-10 ${even ? 'lg:flex-row' : 'lg:flex-row-reverse'}`}>
      <div className="lg:w-1/2">
        <Card className="overflow-hidden p-0! shadow-float">
          <img src={step.image} alt={step.alt} className="w-full" loading="lazy" />
        </Card>
      </div>
      <div className="lg:w-1/2">
        <div className="flex items-center gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-brand-500 font-display text-lg font-bold text-white">{index + 1}</span>
          <h3 className="h3">{step.title}</h3>
        </div>
        <p className="mt-4 text-[15px] leading-relaxed text-slate-600">{step.body}</p>
        <ul className="mt-4 space-y-2">
          {step.points.map((point) => (
            <li key={point} className="flex items-start gap-2 text-[14px] text-slate-600">
              <BadgeCheck size={16} className="mt-0.5 shrink-0 text-pick" />
              {point}
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

function Faq() {
  const [open, setOpen] = useState(0)
  return (
    <div className="space-y-3">
      {FAQS.map((faq, i) => (
        <Card key={faq.q} className="overflow-hidden p-0!">
          <button type="button" onClick={() => setOpen(open === i ? -1 : i)} aria-expanded={open === i} className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left">
            <span className="flex items-center gap-3 font-semibold text-navy-900">
              <CircleQuestionMark size={19} className="shrink-0 text-brand-600" />
              {faq.q}
            </span>
            <ChevronDown size={17} className={`shrink-0 text-slate-400 transition ${open === i ? 'rotate-180' : ''}`} />
          </button>
          {open === i && <p className="border-t border-line px-5 py-4 text-[14px] leading-relaxed text-slate-600">{faq.a}</p>}
        </Card>
      ))}
    </div>
  )
}

export default function Guide() {
  return (
    <>
      <PageHeader eyebrow="Guide" title="처음이어도, 3분이면 충분합니다"
        desc="aptpick은 공공 실거래 데이터와 AI 분석으로 나의 생활 방식에 맞는 집을 찾는 부동산 플랫폼입니다. 설치 없이 체험 계정 하나로 모든 기능을 사용해 볼 수 있습니다.">
        <div className="flex flex-wrap items-center gap-3">
          <Link to="/login" className="btn btn-primary"><Search size={16} />지금 바로 체험하기</Link>
          <a href="#video" className="btn btn-secondary"><Play size={15} />데모 영상 보기</a>
        </div>
      </PageHeader>

      <div className="container-x space-y-20 py-10">
        <nav className="flex flex-wrap items-center justify-center gap-2" aria-label="가이드 목차">
          {[['#video', '데모 영상'], ['#quickstart', '3분 빠른 시작'], ['#persona', '라이프스타일'], ['#how-it-works', '작동 원리'], ['#engineering', '기술 하이라이트'], ['#faq', 'FAQ']].map(([href, label]) => (
            <a key={href} href={href} className="rounded-full border border-line bg-white px-4 py-1.5 text-[14px] font-medium text-slate-600 transition hover:border-brand-400 hover:text-navy-900">
              {label}
            </a>
          ))}
        </nav>

        <VideoSection />

        {/* 3분 빠른 시작 */}
        <section id="quickstart" className="scroll-mt-24">
          <div className="mb-10 text-center">
            <p className="eyebrow mb-2">Quick Start</p>
            <h2 className="h1">3분 빠른 시작</h2>
            <p className="caption mx-auto mt-3 max-w-xl text-[15px]">로그인부터 AI 추천까지, 네 단계면 끝납니다.</p>
          </div>
          <div className="space-y-14">
            {QUICK_STEPS.map((step, i) => <StepCard key={step.title} step={step} index={i} />)}
          </div>
        </section>

        {/* 라이프스타일 페르소나 */}
        <section id="persona" className="scroll-mt-24">
          <div className="mb-10 text-center">
            <p className="eyebrow mb-2">Life Pick</p>
            <h2 className="h1">나의 라이프스타일로 시작</h2>
            <p className="caption mx-auto mt-3 max-w-xl text-[15px]">
              여섯 가지 라이프스타일 중 하나를 고르면, 그 생활에 맞는 조건이 자동으로 채워집니다.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {PERSONAS.map((p) => (
              <Link key={p.id} to={`/recommend?persona=${p.id}`} className="group">
                <Card className="flex h-full items-center gap-4 p-5 transition group-hover:border-brand-300 group-hover:shadow-float">
                  <span className="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 transition group-hover:bg-brand-500 group-hover:text-white">
                    <p.icon size={22} />
                  </span>
                  <span>
                    <span className="block font-display font-bold text-navy-900">{p.title}</span>
                    <span className="mt-0.5 block text-[13px] leading-snug text-slate-500">{p.tagline}</span>
                  </span>
                </Card>
              </Link>
            ))}
          </div>
        </section>

        {/* 작동 원리 */}
        <section id="how-it-works" className="scroll-mt-24">
          <Card className="bg-navy-900 p-8 text-white sm:p-10">
            <div className="mb-8 text-center">
              <p className="eyebrow mb-2 text-brand-300!">How It Works</p>
              <h2 className="h1 text-white!">데이터에서 추천까지, 다섯 단계 파이프라인</h2>
            </div>
            <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              {PIPELINE.map((step, i) => (
                <li key={step.label} className="relative rounded-2xl bg-white/5 p-5 text-center">
                  <span className="num absolute top-3 left-3 text-[12px] font-bold text-brand-300">{String(i + 1).padStart(2, '0')}</span>
                  <span className="mx-auto flex size-12 items-center justify-center rounded-xl bg-brand-500/15 text-brand-300">
                    <step.icon size={22} />
                  </span>
                  <p className="mt-3 font-semibold">{step.label}</p>
                  <p className="mt-1 text-[12px] text-slate-300">{step.desc}</p>
                </li>
              ))}
            </ol>
            <p className="mt-8 text-center text-[14px] leading-relaxed text-slate-300">
              AI는 답을 통보하지 않습니다 — <strong className="text-brand-300">모든 추천과 예측에는 점수·근거·데이터 기준일이 함께 표시</strong>되어,
              사용자가 스스로 검증할 수 있습니다. 이 투명성이 신뢰를 만드는 핵심 설계입니다.
            </p>
          </Card>
        </section>

        {/* 기술 하이라이트 */}
        <section id="engineering" className="scroll-mt-24">
          <div className="mb-10 text-center">
            <p className="eyebrow mb-2">Engineering</p>
            <h2 className="h1">기술 하이라이트</h2>
            <p className="caption mx-auto mt-3 max-w-xl text-[15px]">
              이 서비스는 프로토타입이 아니라 실제 배포 파이프라인 위에서 동작합니다. 화면 뒤에서 일어나는 일들입니다.
            </p>
          </div>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {TECH_HIGHLIGHTS.map((item) => (
              <Card key={item.title} className="p-6">
                <span className="flex size-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                  <item.icon size={20} />
                </span>
                <h3 className="h3 mt-4">{item.title}</h3>
                <p className="mt-2 text-[14px] leading-relaxed text-slate-600">{item.body}</p>
              </Card>
            ))}
          </div>
          <Card className="mt-6 flex flex-col items-center gap-4 border-brand-200 bg-brand-50 p-6 text-center sm:flex-row sm:text-left">
            <span className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-navy-900 text-brand-300">
              <GraduationCap size={22} />
            </span>
            <div className="flex-1">
              <h3 className="font-bold text-navy-900">전체 소스 코드와 개발 문서가 공개되어 있습니다</h3>
              <p className="mt-1 text-[14px] text-slate-600">
                저장소의 README와 docs/에 요구사항 명세부터 설계·테스트·배포 산출물, 트러블슈팅 경험까지 문서화되어 있습니다.
              </p>
            </div>
            <a href={LINKS.github} target="_blank" rel="noreferrer" className="btn btn-primary shrink-0">
              GitHub 저장소 <ArrowRight size={15} />
            </a>
          </Card>
        </section>

        {/* 주의사항 + FAQ */}
        <section id="faq" className="scroll-mt-24">
          <div className="mb-8 text-center">
            <p className="eyebrow mb-2">FAQ</p>
            <h2 className="h1">자주 묻는 질문</h2>
          </div>
          <Card className="mb-6 flex items-start gap-3 border-amber-200 bg-amber-50 p-5">
            <TriangleAlert size={19} className="mt-0.5 shrink-0 text-amber-600" />
            <div className="text-[14px] leading-relaxed text-amber-900">
              <strong className="font-semibold">시연 환경 안내</strong> — 무료 티어 서버라 첫 요청은 깨어나는 데 수십 초 걸릴 수 있습니다.
              Netlify 데모와 시연 수치는 <strong>가상 샘플 데이터</strong>로, 화면에 배지로 표시됩니다. 실거래가 데이터는 국토교통부 기준입니다.
            </div>
          </Card>
          <Faq />
        </section>

        {/* 마무리 CTA */}
        <Card className="bg-navy-900 p-10 text-center text-white">
          <Eye size={30} className="mx-auto text-brand-300" />
          <h2 className="h1 mt-4 text-white!">이제 직접 해볼 차례입니다</h2>
          <p className="mx-auto mt-3 max-w-lg text-[14px] leading-relaxed text-slate-300">
            체험 계정으로 로그인하고 라이프스타일을 골라 보세요. 3분이면 나에게 맞는 집 후보와 그 근거를 확인할 수 있습니다.
          </p>
          <div className="mt-7 flex flex-wrap items-center justify-center gap-3">
            <Link to="/login" className="btn btn-accent">체험 시작하기</Link>
            <Link to="/recommend" className="btn border-white/20 bg-white/10 text-white hover:bg-white/20">Life Pick으로 바로 가기</Link>
          </div>
        </Card>
      </div>
    </>
  )
}
