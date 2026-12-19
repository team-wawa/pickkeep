import { Link } from 'react-router-dom'
import { paths } from '../routes'
import { colorGroupOf } from '../utils/actionColors'
import { actionTypeLabel } from '../utils/actionLabels'
import { formatDay, formatLeadTime, formatTime, isSameDay, startOfDay } from '../utils/date'

// 홈·캘린더 목록에 쓰는 짧은 행동 카드. 누르면 원본 상세로 간다.
// showDate: 시간 앞에 날짜도 보여 줄지 (이번 주 목록은 true, 하루 목록은 false)
export default function ActionSummaryCard({ action, now, showDate = false }) {
  const past = isPast(action, now)
  const done = action.status === 'done'
  const stateClass = past ? ' is-past' : done ? ' is-done' : ''
  const red = action.type === 'expiry' && !past && !done

  return (
    <Link to={paths.capture(action.captureId)} className={`card${stateClass}`}>
      <div className="row">
        <span className={`badge${red ? ' is-danger' : ''}`} data-kind={colorGroupOf(action.type)}>
          {actionTypeLabel(action.type)}
        </span>
        <span className="muted">{whenText(action, showDate)}</span>
      </div>
      <div className="card-title">{action.title}</div>
      <SubLine action={action} />
    </Link>
  )
}

// 지난 일정: 시각이 지났고 아직 완료하지 않은 것. 종일 일정은 그날이 지나면
function isPast(action, now) {
  if (!action.datetime || action.status === 'done') return false
  if (action.allDay) return startOfDay(action.datetime) < startOfDay(now)
  return new Date(action.datetime) < now
}

// "19:00" / "12/2(수) 19:00" / "종일"
function whenText(action, showDate) {
  const time = action.allDay ? '종일' : formatTime(action.datetime)
  return showDate ? `${formatDay(action.datetime)} ${time}` : time
}

// "강남역 · 17:00에 알림", "겨울 캠프 · 12/4 18:00에 알림", "19:50에 알림 · 오픈 10분 전"
function SubLine({ action }) {
  const parts = []
  const place = action.location || (action.captureTitle !== action.title && action.captureTitle)
  if (place) parts.push(place)
  if (action.notifyAt) parts.push(notifyText(action))
  if (action.type === 'ticketing' && action.leadTimeMinutes != null) {
    parts.push(`오픈 ${formatLeadTime(action.leadTimeMinutes)}`)
  }
  if (parts.length === 0) return null
  return <div className="muted">{parts.join(' · ')}</div>
}

function notifyText(action) {
  const time = formatTime(action.notifyAt)
  if (action.datetime && isSameDay(action.notifyAt, action.datetime)) return `${time}에 알림`
  const d = new Date(action.notifyAt)
  return `${d.getMonth() + 1}/${d.getDate()} ${time}에 알림`
}
