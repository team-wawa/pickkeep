import { startOfDay } from './date'

// 지난 일정: 시각이 지났고 아직 완료하지 않은 것. 종일 일정은 그날이 지나면
// (행동 카드와 캘린더 주 보기가 같이 쓴다)
export function isPastAction(action, now) {
  if (!action.datetime || action.status === 'done') return false
  if (action.allDay) return startOfDay(action.datetime) < startOfDay(now)
  return new Date(action.datetime) < now
}
