// 날짜 계산·표시 함수는 utils/ 에 둔다. (화면 코드와 분리)

const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토']

// "2026-12-05T18:00:00+09:00" → "12/5(토) 18:00"
export function formatDateTime(iso, allDay = false) {
  if (!iso) return '날짜 없음'
  const d = new Date(iso)
  const base = `${d.getMonth() + 1}/${d.getDate()}(${WEEKDAYS[d.getDay()]})`
  if (allDay) return base
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${base} ${hh}:${mm}`
}

// 1440 → "1일 전", 10 → "10분 전"
export function formatLeadTime(minutes) {
  if (minutes == null) return ''
  if (minutes >= 1440 && minutes % 1440 === 0) return `${minutes / 1440}일 전`
  if (minutes >= 60 && minutes % 60 === 0) return `${minutes / 60}시간 전`
  return `${minutes}분 전`
}

// 오늘 기준 D-day. 지났으면 음수
export function dDay(iso) {
  if (!iso) return null
  const target = new Date(iso)
  const today = new Date()
  target.setHours(0, 0, 0, 0)
  today.setHours(0, 0, 0, 0)
  return Math.round((target - today) / 86400000)
}

// 그날 0시
export function startOfDay(date) {
  const d = new Date(date)
  d.setHours(0, 0, 0, 0)
  return d
}

// n일 뒤 (음수면 n일 전)
export function addDays(date, n) {
  const d = new Date(date)
  d.setDate(d.getDate() + n)
  return d
}

// 그 주 월요일 0시
export function startOfWeek(date) {
  const d = startOfDay(date)
  const fromMonday = (d.getDay() + 6) % 7
  return addDays(d, -fromMonday)
}

export function isSameDay(a, b) {
  return startOfDay(a).getTime() === startOfDay(b).getTime()
}

// → "12/5(토)"
export function formatDay(date) {
  const d = new Date(date)
  return `${d.getMonth() + 1}/${d.getDate()}(${WEEKDAYS[d.getDay()]})`
}

// → "18:00"
export function formatTime(date) {
  const d = new Date(date)
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

// → "12월 2일 수요일 오후 7:30"
export function formatNow(date) {
  const d = new Date(date)
  const h = d.getHours()
  const ampm = h < 12 ? '오전' : '오후'
  const h12 = h % 12 === 0 ? 12 : h % 12
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${d.getMonth() + 1}월 ${d.getDate()}일 ${WEEKDAYS[d.getDay()]}요일 ${ampm} ${h12}:${mm}`
}

// 알림 시각 → "19:50에 알림" (행동과 같은 날) / "12/4 18:00에 알림"
export function formatNotify(notifyAt, datetime) {
  const time = formatTime(notifyAt)
  if (datetime && isSameDay(notifyAt, datetime)) return `${time}에 알림`
  const d = new Date(notifyAt)
  return `${d.getMonth() + 1}/${d.getDate()} ${time}에 알림`
}
