import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import ActionSummaryCard from '../components/ActionSummaryCard'
import UndatedDrawer from '../components/UndatedDrawer'
import { useActionsInRange } from '../hooks/useActionsInRange'
import { COLOR_GROUPS, colorGroupOf } from '../utils/actionColors'
import { actionTypeLabel } from '../utils/actionLabels'
import { isPastAction } from '../utils/actionState'
import { addDays, formatTime, isSameDay, startOfDay } from '../utils/date'
import { paths } from '../routes'
import './CalendarPage.css'

// 캘린더 탭 (US-21, US-22). 월 보기 모양은 docs/design/screens/02-calendar.png
// - [월] [주] [목록] 보기 전환
//   주 보기: 고른 날짜가 있는 주(일~토) 7일을 표 한 장으로. 하루에 한 줄, 일정은 "시간 제목" 한 줄씩 (색 띠 = 종류)
//   목록 보기: 보고 있는 달에서 일정이 있는 날만 카드로. 오늘보다 앞선 날은 "지난 일정"으로 접어 둔다
// - 헤더: ‹ 2026년 12월 [오늘] ›. [오늘]은 다른 달이나 다른 날짜를 보고 있을 때만 보인다
// - 월 그리드: 행동이 있는 날짜에 종류별 색 점 (다른 종류만 최대 3개, 시간 순. 완료한 행동은 회색)
//   신뢰도 표시는 결과 확인 화면·원본 상세에서만 한다
// - 달력 아래에 색 범례 한 줄
// - 날짜를 누르면 아래에 그날의 행동 카드 목록. 카드를 누르면 원본 상세
// - [이 날 약속 추가]: 고른 날짜를 채운 채 약속 등록 화면을 연다 (US-22)
// - 보기 전환 옆 [날짜 없는 할 일 N]: 날짜가 없어 달력에 못 넣는 행동을 오른쪽에서 나오는 창으로 (세 보기 공통, components/UndatedDrawer.jsx)
//   장소 "가보기"(visit)는 저장 장소 탭에서 보므로 달력에도, 이 창에도 넣지 않는다
const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토']
const MAX_DOTS = 3

// 보기 전환 (US-22). 고른 날짜는 세 보기가 같이 쓴다
const VIEWS = [
  { key: 'month', label: '월' },
  { key: 'week', label: '주' },
  { key: 'list', label: '목록' },
]

export default function CalendarPage() {
  const now = useNow()
  const today = startOfDay(now)
  const [view, setView] = useState('month')
  const [month, setMonth] = useState(() => firstOfMonth(new Date()))
  const [selected, setSelected] = useState(() => startOfDay(new Date()))

  const cells = useMemo(() => monthCells(month), [month])
  const week = useMemo(() => weekDays(selected), [selected])
  // 불러올 기간: 주 보기는 고른 날짜가 있는 주(일~토), 월·목록 보기는 보고 있는 달
  const from = view === 'week' ? week[0] : firstOfMonth(month)
  const to =
    view === 'week' ? addDays(week[0], 7) : new Date(month.getFullYear(), month.getMonth() + 1, 1)
  const { actions, loading, error, reload } = useActionsInRange(from, to)

  // 날짜별로 묶기 (시간 순). 불러오는 동안에는 이전 기간 일정이 남지 않게 비운다
  // 시간 순으로 넣으므로 Map의 날짜 순서도 날짜순이다
  const byDay = useMemo(() => {
    const map = new Map()
    if (loading) return map
    const dated = actions.filter((a) => a.datetime && a.type !== 'visit')
    for (const a of [...dated].sort(byTime)) {
      const key = dayKey(a.datetime)
      map.set(key, [...(map.get(key) || []), a])
    }
    return map
  }, [actions, loading])

  const items = byDay.get(dayKey(selected)) || []
  // 목록 보기: 일정이 있는 날만. 오늘보다 앞선 날은 "지난 일정"으로 접는다
  const listDays = [...byDay.values()].map((list) => startOfDay(list[0].datetime))
  const pastDays = listDays.filter((date) => date < today)
  const comingDays = listDays.filter((date) => date >= today)
  const pastCount = pastDays.reduce((sum, date) => sum + byDay.get(dayKey(date)).length, 0)
  // 지난 달을 보고 있으면 전부 지난 일정이라 처음부터 펼쳐 둔다
  const monthIsPast = month < firstOfMonth(today)

  // ‹ › : 주 보기는 한 주씩, 월·목록 보기는 한 달씩
  function move(delta) {
    if (view === 'week') {
      const next = addDays(selected, delta * 7)
      setSelected(next)
      setMonth(firstOfMonth(next))
      return
    }
    const next = new Date(month.getFullYear(), month.getMonth() + delta, 1)
    setMonth(next)
    setSelected(isSameMonth(next, today) ? today : next)
  }
  function goToday() {
    setMonth(firstOfMonth(today))
    setSelected(today)
  }
  const showToday = !isSameMonth(month, today) || !isSameDay(selected, today)
  const unit = view === 'week' ? '주' : '달'
  const title =
    view === 'week'
      ? `${monthDay(week[0])} ~ ${monthDay(week[6])}`
      : `${month.getFullYear()}년 ${month.getMonth() + 1}월`

  const status = (
    <>
      {loading && <div className="empty">불러오는 중…</div>}
      {error && (
        <div className="empty stack">
          <span>일정을 불러오지 못했어요</span>
          <button type="button" className="chip cal-retry" onClick={reload}>
            다시 시도
          </button>
        </div>
      )}
    </>
  )
  const ready = !loading && !error

  return (
    <div className="cal-page">
      <header className="cal-head">
        <button
          type="button"
          className="cal-nav"
          aria-label={`이전 ${unit}`}
          onClick={() => move(-1)}
        >
          ‹
        </button>
        <div className="cal-title-wrap">
          <h1 className="page-title cal-title" aria-live="polite">
            {title}
          </h1>
          {showToday && (
            <button type="button" className="chip cal-today" onClick={goToday}>
              오늘
            </button>
          )}
        </div>
        <button
          type="button"
          className="cal-nav"
          aria-label={`다음 ${unit}`}
          onClick={() => move(1)}
        >
          ›
        </button>
      </header>

      <div className="cal-toolbar">
        <div className="cal-views" role="group" aria-label="보기 전환">
          {VIEWS.map((v) => (
            <button
              key={v.key}
              type="button"
              className="chip"
              aria-pressed={view === v.key}
              onClick={() => {
                setView(v.key)
                setMonth(firstOfMonth(selected))
              }}
            >
              {v.label}
            </button>
          ))}
        </div>
        <UndatedDrawer />
      </div>

      {view === 'month' && (
        <>
          <section className="card cal-grid-card" aria-label="월 달력">
            <div className="cal-grid cal-weekdays" aria-hidden="true">
              {WEEKDAYS.map((w, i) => (
                <span key={w} className={i === 0 ? 'is-sun' : ''}>
                  {w}
                </span>
              ))}
            </div>
            <div className="cal-grid">
              {cells.map((date, i) =>
                date ? (
                  <DayCell
                    key={i}
                    date={date}
                    list={byDay.get(dayKey(date)) || []}
                    isToday={isSameDay(date, today)}
                    isSelected={isSameDay(date, selected)}
                    onSelect={() => setSelected(date)}
                  />
                ) : (
                  <span key={i} />
                ),
              )}
            </div>
            <Legend />
          </section>

          <section className="stack">
            <div className="cal-day-head">
              <h2 className="section-title">{dayTitle(selected)}</h2>
              <div className="cal-day-add">
                <Link className="chip" to={`${paths.manualEntry}?date=${dateParam(selected)}`}>
                  이 날 할 일 추가
                </Link>
                <Link className="chip" to={paths.appointmentNew(dateParam(selected))}>
                  이 날 약속 추가
                </Link>
              </div>
            </div>
            {status}
            {ready && items.length === 0 && <div className="empty">일정이 없어요</div>}
            {ready && items.map((a) => <ActionSummaryCard key={a.id} action={a} now={now} />)}
          </section>
        </>
      )}

      {view === 'week' && (
        <>
          {status}
          {ready && (
            <section className="card cal-week" aria-label="주간 일정">
              {week.map((date) => (
                <WeekRow
                  key={date.getTime()}
                  date={date}
                  list={byDay.get(dayKey(date)) || []}
                  isToday={isSameDay(date, today)}
                  now={now}
                />
              ))}
              <Legend />
            </section>
          )}
        </>
      )}

      {view === 'list' && (
        <div className="stack cal-days">
          {status}
          {ready && listDays.length === 0 && <div className="empty">이번 달 일정이 없어요</div>}
          {ready && pastDays.length > 0 && (
            // key: 달을 넘기면 접힘 상태를 처음으로 되돌린다
            <details key={month.getTime()} className="fold cal-past" open={monthIsPast}>
              <summary>
                <h2 className="section-title">
                  지난 일정<span className="section-count">{pastCount}개</span>
                </h2>
                <span className="chev" aria-hidden="true" />
              </summary>
              <div className="stack cal-days">
                {pastDays.map((date) => (
                  <DaySection
                    key={date.getTime()}
                    date={date}
                    list={byDay.get(dayKey(date))}
                    today={today}
                    now={now}
                    nested
                  />
                ))}
              </div>
            </details>
          )}
          {ready &&
            comingDays.map((date) => (
              <DaySection
                key={date.getTime()}
                date={date}
                list={byDay.get(dayKey(date))}
                today={today}
                now={now}
              />
            ))}
          {ready && pastDays.length > 0 && comingDays.length === 0 && !monthIsPast && (
            <div className="empty">이번 달에 남은 일정이 없어요</div>
          )}
        </div>
      )}
    </div>
  )
}

// 색 설명 한 줄 (월 보기의 점, 주 보기의 색 띠 공용)
function Legend() {
  return (
    <ul className="cal-legend" aria-label="색 설명">
      {COLOR_GROUPS.map((group) => (
        <li key={group.key}>
          <span className="cal-dot" data-kind={group.key} aria-hidden="true" />
          {group.label}
        </li>
      ))}
    </ul>
  )
}

// 주 보기의 하루 한 줄: 왼쪽에 요일·날짜, 오른쪽에 그날 일정을 "시간 제목" 한 줄씩
// 일정이 없는 날도 줄은 남겨서 한 주가 표처럼 보인다
function WeekRow({ date, list, isToday, now }) {
  const dateClass = ['cal-week-date', date.getDay() === 0 && 'is-sun', isToday && 'is-today']
    .filter(Boolean)
    .join(' ')
  return (
    <div className="cal-week-row">
      <h2 className={dateClass} aria-label={`${dayTitle(date)}${isToday ? ', 오늘' : ''}`}>
        <span className="cal-week-name">{WEEKDAYS[date.getDay()]}</span>
        <span className="cal-week-num">{date.getDate()}</span>
      </h2>
      {list.length === 0 ? (
        <p className="cal-week-none">일정 없음</p>
      ) : (
        <ul className="cal-week-items">
          {list.map((a) => (
            <li key={a.id}>
              <WeekItem action={a} now={now} />
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

// 주 보기의 일정 한 줄. 색 띠로 종류를 보여 주고, 누르면 원본 상세
// 완료한 일정은 흐리게 + 취소선, 지난 일정은 종류 색 없이 회색 (종류는 aria-label 로도 알린다)
function WeekItem({ action, now }) {
  const time = action.allDay ? '종일' : formatTime(action.datetime)
  const done = action.status === 'done'
  const state = done ? ' is-done' : isPastAction(action, now) ? ' is-past' : ''
  return (
    <Link
      to={paths.capture(action.captureId)}
      className={`cal-week-item${state}`}
      data-kind={colorGroupOf(action.type)}
      aria-label={`${actionTypeLabel(action.type)}, ${time}, ${action.title}${done ? ', 완료' : ''}`}
    >
      <span className="cal-week-time">{time}</span>
      <span className="cal-week-title">{action.title}</span>
    </Link>
  )
}

// 목록 보기의 하루 묶음: 날짜 제목 + 그날 행동 카드
// 제목 옆에 오늘 / 내일 / D-3 처럼 남은 날을 붙인다. nested: "지난 일정" 안이면 제목을 한 단계 낮춘다
function DaySection({ date, list, today, now, nested = false }) {
  const Title = nested ? 'h3' : 'h2'
  const left = Math.round((date - today) / 86400000)
  return (
    <section className="cal-day-section">
      <Title className={left === 0 ? 'section-title is-today' : 'section-title'}>
        {dayTitle(date)}
        {left === 0 && ' · 오늘'}
        {left > 0 && <span className="section-count">{left === 1 ? '내일' : `D-${left}`}</span>}
      </Title>
      {list.map((a) => (
        <ActionSummaryCard key={a.id} action={a} now={now} />
      ))}
    </section>
  )
}

// 날짜 칸 하나. 행동이 있으면 종류별 색 점
// 점이 없는 날도 자리는 비워 둬서, 점 유무와 상관없이 숫자 높이가 같다
function DayCell({ date, list, isToday, isSelected, onSelect }) {
  const className = [
    'cal-day',
    date.getDay() === 0 && 'is-sun',
    isToday && 'is-today',
    isSelected && 'is-selected',
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <button
      type="button"
      className={className}
      aria-pressed={isSelected}
      aria-label={`${date.getMonth() + 1}월 ${date.getDate()}일${list.length ? `, 일정 ${list.length}개` : ''}`}
      onClick={onSelect}
    >
      <span>{date.getDate()}</span>
      <span className="cal-dots">
        {dayDots(list).map((dot) => (
          <span key={dot.kind} className="cal-dot" data-kind={dot.kind} data-done={dot.done} />
        ))}
      </span>
    </button>
  )
}

// 그날 행동 → 점 목록. 같은 색 묶음은 점 하나, 시간 순으로 최대 3개.
// 그 묶음의 행동이 모두 완료면 회색 점 (list 는 이미 시간 순)
function dayDots(list) {
  const groups = new Map()
  for (const a of list) {
    const kind = colorGroupOf(a.type)
    const done = a.status === 'done'
    groups.set(kind, groups.has(kind) ? groups.get(kind) && done : done)
  }
  return [...groups].slice(0, MAX_DOTS).map(([kind, done]) => ({ kind, done }))
}

// 1분마다 현재 시각을 갱신 (지난 일정 회색 표시)
function useNow() {
  const [now, setNow] = useState(() => new Date())
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 60 * 1000)
    return () => clearInterval(timer)
  }, [])
  return now
}

function firstOfMonth(date) {
  return new Date(date.getFullYear(), date.getMonth(), 1)
}

function isSameMonth(a, b) {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth()
}

// 그 달 달력 칸. 일요일부터 시작, 앞뒤 빈 칸은 null
function monthCells(month) {
  const first = firstOfMonth(month)
  const days = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate()
  const weeks = Math.ceil((first.getDay() + days) / 7)
  return Array.from({ length: weeks * 7 }, (_, i) => {
    const offset = i - first.getDay()
    return offset >= 0 && offset < days ? addDays(first, offset) : null
  })
}

// 같은 날 비교용 키 (기기 시간대 기준)
function dayKey(date) {
  const d = new Date(date)
  return `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`
}

// 고른 날짜가 있는 주의 7일 (일요일부터, 월 그리드와 같은 순서)
function weekDays(date) {
  const sunday = addDays(startOfDay(date), -date.getDay())
  return Array.from({ length: 7 }, (_, i) => addDays(sunday, i))
}

// "12/13"
function monthDay(date) {
  return `${date.getMonth() + 1}/${date.getDate()}`
}

// 약속 등록 화면에 넘기는 날짜 'YYYY-MM-DD' (기기 시간대 기준)
function dateParam(date) {
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

// "12월 2일 (수)"
function dayTitle(date) {
  return `${date.getMonth() + 1}월 ${date.getDate()}일 (${WEEKDAYS[date.getDay()]})`
}

// 시간 순. 같은 날이면 종일 일정이 먼저
function byTime(a, b) {
  const ta = a.allDay ? startOfDay(a.datetime) : new Date(a.datetime)
  const tb = b.allDay ? startOfDay(b.datetime) : new Date(b.datetime)
  return ta - tb
}
