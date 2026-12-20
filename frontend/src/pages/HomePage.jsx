import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import ActionSummaryCard from '../components/ActionSummaryCard'
import PushBanner from '../components/PushBanner'
import UndatedActions from '../components/UndatedActions'
import { getMyShares } from '../api/shares'
import { useActionsInRange } from '../hooks/useActionsInRange'
import { isCoupon } from '../utils/coupon'
import { paths } from '../routes'
import {
  addDays,
  dDay,
  formatDay,
  formatNow,
  formatTime,
  isSameDay,
  startOfDay,
  startOfWeek,
} from '../utils/date'
import './HomePage.css'

const DAY_COUNT = 8 // 쿠폰 만료 범위: 오늘 + 7일
const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토']

// 홈 = 대시보드 (US-19). 모양은 docs/design/screens/01-home.png
// - 맨 위: 알림이 꺼져 있으면 알림 켜기 안내 (US-09, PushBanner)
// - 요일 줄: 이번 주 일~토에서 날짜를 골라 그날 일정 보기 (처음엔 오늘, 옆으로 밀어도 넘어감, 일정 있는 날은 점)
// - 이번 주 일정: 일~토 (접기·펼치기, 처음엔 접힌 채로 시작)
// - 날짜 없는 할 일: 날짜가 없어 위 칸·쿠폰 탭에 안 나오는 행동. 접지 않고 늘 펼쳐 둔다 (components/UndatedActions.jsx)
// - 7일 안에 만료되는 쿠폰: 기프티콘 원본의 expiry 행동 (utils/coupon.js)
// - 공유 중인 공지: 다음 기한과 완료 인원
// 카드가 없는 칸은 "…없어요"로 알려 준다. 모든 목록은 시간 순. 지난 일정은 회색, 완료한 일정은 파란색
// 카드를 누르면 원본 상세
export default function HomePage() {
  const now = useNow()
  const today = startOfDay(now)
  const weekStart = startOfWeek(now)
  const weekEnd = addDays(weekStart, 7)
  const rangeEnd = new Date(Math.max(weekEnd, addDays(today, DAY_COUNT)))

  const { actions, loading, error, reload } = useActionsInRange(weekStart, rangeEnd)
  const sorted = useMemo(() => [...actions].sort(byTime), [actions])

  const weekActions = sorted.filter((a) => inRange(a.datetime, weekStart, weekEnd))
  const coupons = sorted.filter(
    (a) =>
      isCoupon(a) &&
      a.status !== 'done' &&
      inRange(a.datetime, today, addDays(today, DAY_COUNT)),
  )

  return (
    <div className="home">
      <header>
        <div className="muted">{formatNow(now)}</div>
        <h1 className="page-title">이번 주 챙길 것</h1>
      </header>

      <PushBanner />

      {loading && <div className="empty">불러오는 중…</div>}

      {error && (
        <div className="empty stack">
          <span>일정을 불러오지 못했어요</span>
          <button type="button" className="chip home-retry" onClick={reload}>
            다시 시도
          </button>
        </div>
      )}

      {!loading && !error && (
        <>
          <DaySlider actions={sorted} today={today} now={now} />

          <Section
            title="이번 주 일정"
            defaultOpen={false}
            count={`${formatDay(weekStart)}~${formatDay(addDays(weekEnd, -1))} · ${weekActions.length}개`}
          >
            {weekActions.length === 0 ? (
              <div className="empty">이번 주 일정이 없어요</div>
            ) : (
              weekActions.map((a) => <ActionSummaryCard key={a.id} action={a} now={now} showDate />)
            )}
          </Section>

          <UndatedActions />

          <Section title="7일 안에 만료되는 쿠폰" count={`${coupons.length}개`}>
            {coupons.length === 0 ? (
              <div className="empty">곧 만료되는 쿠폰이 없어요</div>
            ) : (
              coupons.map((a) => <CouponCard key={a.id} action={a} />)
            )}
          </Section>

          <SharedNotices />
        </>
      )}
    </div>
  )
}

// 이번 주 일~토 중 하루를 골라 보기. 처음엔 오늘이 골라져 있다
function DaySlider({ actions, today, now }) {
  const [index, setIndex] = useState(() => today.getDay())
  const [touchX, setTouchX] = useState(null)
  const days = Array.from({ length: 7 }, (_, i) => addDays(startOfWeek(today), i))
  const day = days[index]
  const items = actions.filter((a) => a.datetime && isSameDay(a.datetime, day))
  const go = (n) => setIndex(Math.max(0, Math.min(days.length - 1, n)))

  function onTouchEnd(e) {
    if (touchX == null) return
    const dx = e.changedTouches[0].clientX - touchX
    if (dx < -40) go(index + 1)
    else if (dx > 40) go(index - 1)
    setTouchX(null)
  }

  return (
    <section className="stack" aria-label="날짜별 일정">
      <div className="home-week" role="group" aria-label="날짜 고르기">
        {days.map((d, i) => {
          const n = actions.filter((a) => a.datetime && isSameDay(a.datetime, d)).length
          return (
            <button
              key={i}
              type="button"
              aria-pressed={i === index}
              aria-label={`${formatDay(d)} 일정 ${n}개`}
              className={`home-week-day${i === index ? ' is-on' : ''}`}
              onClick={() => go(i)}
            >
              <span className="home-week-name">{WEEKDAYS[d.getDay()]}</span>
              <span className="home-week-num">{d.getDate()}</span>
              <span className="home-week-dots" aria-hidden="true">
                {n > 0 && '•'.repeat(Math.min(n, 3))}
              </span>
            </button>
          )
        })}
      </div>

      <div
        className="stack"
        role="region"
        aria-label="고른 날 일정"
        onTouchStart={(e) => setTouchX(e.touches[0].clientX)}
        onTouchEnd={onTouchEnd}
      >
        <div className={`home-day-label${isSameDay(day, today) ? ' is-today' : ''}`}>
          {dayLabel(day, today)}
        </div>
        {items.length === 0 ? (
          <div className="empty">일정이 없어요</div>
        ) : (
          items.map((a) => <ActionSummaryCard key={a.id} action={a} now={now} />)
        )}
      </div>
    </section>
  )
}

// 제목 줄을 누르면 접히고 펴지는 칸
function Section({ title, count, defaultOpen = true, children }) {
  return (
    <details className="fold" open={defaultOpen}>
      <summary>
        <h2 className="section-title">
          {title}
          <span className="section-count">{count}</span>
        </h2>
        <span className="chev" aria-hidden="true" />
      </summary>
      <div className="stack">{children}</div>
    </details>
  )
}

function CouponCard({ action }) {
  const left = dDay(action.datetime)
  return (
    <Link to={paths.capture(action.captureId)} className="card">
      <div className="row">
        <span className="card-title">{action.captureTitle || action.title}</span>
        <span className="badge is-danger">{left === 0 ? 'D-day' : `D-${left}`}</span>
      </div>
      <div className="muted">{formatDay(action.datetime)} 만료</div>
    </Link>
  )
}

// 공유 중인 공지
function SharedNotices() {
  const [shares, setShares] = useState([])

  useEffect(() => {
    getMyShares()
      .then(setShares)
      .catch(() => setShares([]))
  }, [])

  return (
    <Section title="공유 중인 공지" count={`${shares.length}개`}>
      {shares.length === 0 && <div className="empty">공유 중인 공지가 없어요</div>}
      {shares.map((s) => (
        <Link key={s.captureId} to={paths.capture(s.captureId)} className="card">
          <div className="card-title">{s.title}</div>
          {s.nextAction && (
            <div className="muted">
              다음 기한: {s.nextAction.title} {formatDay(s.nextAction.datetime)}
              {/* 종일 일정은 0시로 저장돼서 시각을 빼고 날짜만 */}
              {s.nextAction.allDay ? '' : ` ${formatTime(s.nextAction.datetime)}`}까지
            </div>
          )}
          {s.counts.length > 0 && (
            <div className="muted home-share-count">
              완료한 사람 · {s.counts.map((c) => `${c.label} ${c.done}명`).join(' · ')}
            </div>
          )}
        </Link>
      ))}
    </Section>
  )
}

// 1분마다 현재 시각을 갱신 (상단 시각, 지난 일정 회색 표시)
function useNow() {
  const [now, setNow] = useState(() => new Date())
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 60 * 1000)
    return () => clearInterval(timer)
  }, [])
  return now
}

function dayLabel(day, today) {
  if (isSameDay(day, today)) return `오늘 · ${formatDay(day)}`
  if (isSameDay(day, addDays(today, 1))) return `내일 · ${formatDay(day)}`
  if (isSameDay(day, addDays(today, -1))) return `어제 · ${formatDay(day)}`
  return formatDay(day)
}

function inRange(iso, from, to) {
  if (!iso) return false
  const t = new Date(iso)
  return t >= from && t < to
}

// 시간 순. 같은 날이면 종일 일정이 먼저
function byTime(a, b) {
  const ta = a.allDay ? startOfDay(a.datetime) : new Date(a.datetime)
  const tb = b.allDay ? startOfDay(b.datetime) : new Date(b.datetime)
  return ta - tb
}
