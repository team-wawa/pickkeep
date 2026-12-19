import { useState } from 'react'
import { defaultLead, notifyTime, splitMinutes } from '../utils/leadTime'
import { formatDay, formatTime } from '../utils/date'
import './ActionForm.css'

// 행동 수정·추가 공용 입력 칸 (US-06). 모양은 docs/design/screens/12-action-edit, 13-action-new
// initial: 처음 값 (추가할 때는 비어 있음)
// onSubmit(values): 저장 버튼. values는 api/actions.js updateAction·createAction에 그대로 넘긴다
export const TYPE_OPTIONS = [
  ['submission', '제출 기한'],
  ['payment', '입금·결제 기한'],
  ['refund', '환불 기한'],
  ['ticketing', '티켓팅 오픈'],
  ['event', '행사·일정'],
  ['appointment', '약속'],
  ['expiry', '만료'],
  ['visit', '방문'],
  ['other', '기타'],
]

export default function ActionForm({ initial = {}, submitLabel, saving, onSubmit }) {
  const startType = initial.type ?? 'submission'
  const [title, setTitle] = useState(initial.title ?? '')
  const [type, setType] = useState(startType)
  const [date, setDate] = useState(initial.datetime ? toDateInput(initial.datetime) : '')
  const [time, setTime] = useState(
    initial.datetime && !initial.allDay ? formatTime(initial.datetime) : '',
  )
  const [allDay, setAllDay] = useState(Boolean(initial.allDay))
  const [location, setLocation] = useState(initial.location ?? '')
  const [lead, setLead] = useState(splitMinutes(initial.leadTimeMinutes ?? defaultLead(startType)))
  const [leadTouched, setLeadTouched] = useState(false)

  const leadMinutes = toMinutes(lead)
  const leadValid = leadMinutes != null
  const auto = leadValid && leadMinutes === defaultLead(type)
  const datetime = date ? toDatetime(date, allDay ? '' : time) : null

  // 종류를 바꾸면, 사용자가 알림 시점을 직접 고치지 않았을 때만 기본값으로
  function changeType(next) {
    setType(next)
    if (!leadTouched) setLead(splitMinutes(defaultLead(next)))
  }

  function changeLead(key, value) {
    setLeadTouched(true)
    setLead((l) => ({ ...l, [key]: value }))
  }

  const preview = leadPreview(datetime, allDay, leadMinutes, leadValid)
  // 알림 시각이 이미 지났어도 저장은 된다 (안내 문구만). 잘못된 숫자만 막는다
  const canSubmit = title.trim() && leadValid && !saving

  function submit(e) {
    e.preventDefault()
    if (!canSubmit) return
    onSubmit({
      title: title.trim(),
      type,
      datetime: datetime ? datetime.toISOString() : null,
      allDay: Boolean(datetime) && allDay,
      location: location.trim() || null,
      leadTimeMinutes: datetime ? leadMinutes : null,
    })
  }

  return (
    <form className="action-form" onSubmit={submit}>
      <div className="field">
        <label htmlFor="af-title">제목</label>
        <input
          id="af-title"
          maxLength={200}
          className="input"
          placeholder="예: 보증금 환불 신청하기"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
      </div>

      <div className="field">
        <label htmlFor="af-type">종류</label>
        <select
          id="af-type"
          className="input"
          value={type}
          onChange={(e) => changeType(e.target.value)}
        >
          {TYPE_OPTIONS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>

      <div className="action-form-row">
        <div className="field">
          <label htmlFor="af-date">날짜</label>
          <input
            id="af-date"
            className="input"
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="af-time">시각</label>
          <input
            id="af-time"
            className="input"
            type="time"
            value={time}
            disabled={allDay}
            onChange={(e) => setTime(e.target.value)}
          />
        </div>
      </div>
      <label className="action-form-check">
        <input type="checkbox" checked={allDay} onChange={(e) => setAllDay(e.target.checked)} />
        종일 (시간 없음)
      </label>

      <div className="field">
        <label htmlFor="af-place">장소</label>
        <input
          id="af-place"
          maxLength={300}
          className="input"
          placeholder="없으면 비워 두세요"
          value={location}
          onChange={(e) => setLocation(e.target.value)}
        />
      </div>

      <div className="field">
        <label htmlFor="af-days">알림 시점</label>
        <div className="action-form-lead">
          <LeadInput
            id="af-days"
            label="일"
            max={MAX_LEAD_DAYS}
            value={lead.days}
            onChange={(v) => changeLead('days', v)}
          />
          <span>일</span>
          <LeadInput
            label="시간"
            max={23}
            value={lead.hours}
            onChange={(v) => changeLead('hours', v)}
          />
          <span>시간</span>
          <LeadInput
            label="분"
            max={59}
            value={lead.minutes}
            onChange={(v) => changeLead('minutes', v)}
          />
          <span>분 전</span>
          {auto && <span className="badge">자동</span>}
        </div>
        {preview.text && (
          <div className={`action-form-preview${preview.bad ? ' is-bad' : ''}`}>{preview.text}</div>
        )}
        {!auto && (
          <button
            type="button"
            className="action-form-reset"
            onClick={() => {
              setLeadTouched(false)
              setLead(splitMinutes(defaultLead(type)))
            }}
          >
            자동으로 되돌리기
          </button>
        )}
      </div>

      <div className="action-form-info">날짜나 종류를 바꾸면 알림 시각이 다시 계산돼요.</div>

      <button type="submit" className="btn btn-primary" disabled={!canSubmit}>
        {saving ? '저장 중…' : submitLabel}
      </button>
    </form>
  )
}

function LeadInput({ id, label, max, value, onChange }) {
  return (
    <input
      id={id}
      className="input action-form-num"
      type="number"
      min="0"
      max={max}
      inputMode="numeric"
      aria-label={label}
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  )
}

// { days, hours, minutes } → 분. 잘못된 값이면 null
const MAX_LEAD_DAYS = 365 // 알림 시점은 최대 1년 전까지 (서버 제한)

function toMinutes({ days, hours, minutes }) {
  const [d, h, m] = [days, hours, minutes].map((x) => Number(x === '' ? 0 : x))
  if ([d, h, m].some((x) => Number.isNaN(x) || x < 0) || h > 23 || m > 59) return null
  const total = d * 1440 + h * 60 + m
  return total <= MAX_LEAD_DAYS * 1440 ? total : null
}

// 알림 미리 보기: "12/6(일) 23:59에 알려드려요" / 잘못된 값·지난 시각이면 빨간 글씨
function leadPreview(datetime, allDay, leadMinutes, valid) {
  if (!valid) {
    return { text: '시간은 0~23, 분은 0~59, 알림은 최대 1년 전까지 적어 주세요.', bad: true }
  }
  if (!datetime) return { text: '날짜를 넣으면 알림 시각이 정해져요.', bad: false }
  const at = notifyTime(datetime, allDay, leadMinutes)
  if (at < new Date()) {
    return { text: '알림 시각이 이미 지났어요. 저장은 되지만 알림은 오지 않아요.', bad: true }
  }
  return { text: `${formatDay(at)} ${formatTime(at)}에 알려드려요`, bad: false }
}

// Date → "2026-12-07" (내 기기 시간 기준)
function toDateInput(iso) {
  const d = new Date(iso)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

// "2026-12-07" + "23:59" → Date. 시각이 없으면 그날 0시
function toDatetime(date, time) {
  return new Date(`${date}T${time || '00:00'}`)
}
