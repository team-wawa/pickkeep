import { useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useActionsInRange } from '../hooks/useActionsInRange'
import { paths } from '../routes'
import { isCoupon } from '../utils/coupon'
import { addDays, dDay, formatDay, startOfDay } from '../utils/date'
import './CouponsPage.css'

// 쿠폰 탭 (US-14, US-20). 모양은 docs/design/screens/05-coupons.png
// 보여주는 데이터: category gifticon 원본의 expiry 행동
// - 요약: 사용 가능 N장, 7일 안에 만료 N장, 이번 달 사용 N장 (금액 칸이 없어 장수로 표시)
// - 사용 가능: 만료가 가까운 순, D-day 표시
// - 사용 완료: expiry 행동이 완료된 쿠폰 (접기·펼치기)
// - 만료됨: 날짜가 지났고 완료하지 않은 쿠폰 (접기·펼치기)
// 이동: 쿠폰을 누르면 원본 상세 (바코드 크게 보기)
const SOON_DAYS = 7
// 지난 쿠폰은 90일 전까지, 앞으로는 1년 뒤 만료까지 불러온다
const PAST_DAYS = 90
const FUTURE_DAYS = 365

export default function CouponsPage() {
  const today = startOfDay(new Date())
  const from = addDays(today, -PAST_DAYS)
  const to = addDays(today, FUTURE_DAYS)
  const { actions, loading, error, reload } = useActionsInRange(from, to)

  const { available, used, expired } = useMemo(() => {
    // 기프티콘 원본의 만료 행동만 (공지의 서류 만료 등은 빼기, utils/coupon.js)
    const coupons = actions.filter(isCoupon)
    const byDate = (a, b) => new Date(a.datetime) - new Date(b.datetime)
    return {
      available: coupons.filter((a) => a.status !== 'done' && dDay(a.datetime) >= 0).sort(byDate),
      used: coupons.filter((a) => a.status === 'done').sort((a, b) => byDate(b, a)),
      expired: coupons
        .filter((a) => a.status !== 'done' && dDay(a.datetime) < 0)
        .sort((a, b) => byDate(b, a)),
    }
  }, [actions])

  const soonCount = available.filter((a) => dDay(a.datetime) <= SOON_DAYS).length
  const now = new Date()
  const usedThisMonth = used.filter((a) => {
    const d = new Date(a.datetime)
    return d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth()
  }).length

  return (
    <div className="coupons-page stack">
      <h1 className="page-title">쿠폰 보관함</h1>

      {loading && <div className="empty">불러오는 중…</div>}

      {error && !loading && (
        <div className="empty">
          일정을 불러오지 못했어요
          <button type="button" className="chip" onClick={reload}>
            다시 시도
          </button>
        </div>
      )}

      {!loading && !error && (
        <>
          <div className="coupons-summary">
            <SummaryCard label="사용 가능" value={`${available.length}장`} />
            <SummaryCard label="7일 안에 만료" value={`${soonCount}장`} danger={soonCount > 0} />
            <SummaryCard label="이번 달 사용" value={`${usedThisMonth}장`} />
          </div>

          <section className="stack">
            <h2 className="section-title">사용 가능 · 만료 가까운 순</h2>
            {available.length === 0 ? (
              <div className="empty">사용할 수 있는 쿠폰이 없어요</div>
            ) : (
              available.map((a) => <CouponCard key={a.id} action={a} />)
            )}
          </section>

          <FoldList title="사용 완료" items={used} />
          <FoldList title="만료됨" items={expired} />
        </>
      )}
    </div>
  )
}

function SummaryCard({ label, value, danger }) {
  return (
    <div className="card coupons-summary-card">
      <div className="muted">{label}</div>
      <div className={danger ? 'coupons-summary-value is-danger' : 'coupons-summary-value'}>
        {value}
      </div>
    </div>
  )
}

// 쿠폰 1장. 누르면 원본 상세
function CouponCard({ action, past }) {
  const left = dDay(action.datetime)
  const name = action.captureTitle || action.title
  return (
    <Link
      to={paths.capture(action.captureId)}
      className={past ? 'card coupon-card is-ended' : 'card coupon-card'}
    >
      <span className="coupon-thumb" aria-hidden="true" />
      <div className="coupon-body">
        <div className="card-title">{name}</div>
        <div className="muted">
          {action.location ? `${action.location} · ` : ''}
          {formatDay(action.datetime)}
          {past ? ' 만료' : '까지'}
        </div>
      </div>
      {!past && (
        <span className={left <= SOON_DAYS ? 'badge is-danger' : 'badge'}>
          {left === 0 ? 'D-day' : `D-${left}`}
        </span>
      )}
    </Link>
  )
}

// 접었다 펴는 목록 (사용 완료, 만료됨)
function FoldList({ title, items }) {
  return (
    <details className="fold">
      <summary>
        <h2 className="section-title">
          {title} {items.length}장
        </h2>
        <span className="chev" aria-hidden="true" />
      </summary>
      <div className="stack">
        {items.length === 0 ? (
          <div className="empty">없어요</div>
        ) : (
          items.map((a) => <CouponCard key={a.id} action={a} past />)
        )}
      </div>
    </details>
  )
}
