// 알림 시점 (lead_time_minutes) 계산. 기본값은 docs/ai-output-format.md "알림 리드타임 기본값"
const DEFAULT_LEAD = {
  submission: 4320, // 3일 전
  payment: 1440, // 1일 전
  refund: 2880, // 2일 전
  ticketing: 10, // 10분 전
  event: 1440,
  appointment: 120, // 2시간 전
  expiry: 4320,
  visit: null, // 알림 없음
  other: 1440,
}

export function defaultLead(type) {
  return DEFAULT_LEAD[type] ?? 1440
}

// 분 → { days, hours, minutes }
export function splitMinutes(total) {
  const m = total ?? 0
  return { days: Math.floor(m / 1440), hours: Math.floor((m % 1440) / 60), minutes: m % 60 }
}

// "1일", "2시간", "1일 2시간 30분"
export function formatLead(total) {
  const { days, hours, minutes } = splitMinutes(total)
  const parts = []
  if (days) parts.push(`${days}일`)
  if (hours) parts.push(`${hours}시간`)
  if (minutes) parts.push(`${minutes}분`)
  return parts.join(' ') || '0분'
}

// 알림 보낼 시각. 종일 일정은 그날 09:00 기준 (PRD 알림 규칙)
export function notifyTime(datetime, allDay, leadMinutes) {
  const base = new Date(datetime)
  if (allDay) base.setHours(9, 0, 0, 0)
  return new Date(base.getTime() - leadMinutes * 60000)
}
