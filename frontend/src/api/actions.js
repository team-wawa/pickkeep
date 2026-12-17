// 행동(actions) 관련 서버 호출.
// 서버 응답 모양이 바뀌면 이 파일의 toAction()만 고치면 된다. 화면은 toAction()이 만든 값만 쓴다.
// 응답 모양: PRD 12장 GET /actions
import { apiFetch } from './client'

// 서버 응답 1건 → 화면에서 쓰는 모양
function toAction(row) {
  return {
    id: row.id,
    captureId: row.capture_id,
    captureTitle: row.captures?.title ?? row.capture_title ?? '',
    type: row.action_type,
    title: row.title,
    datetime: row.datetime,
    allDay: Boolean(row.all_day),
    location: row.location ?? null,
    notifyAt: row.notify_at ?? null,
    leadTimeMinutes: row.lead_time_minutes ?? null,
    status: row.status,
    confidence: row.confidence ?? null, // high / medium / low
  }
}

// 기간 안의 행동 목록 (홈, 캘린더, 쿠폰 공용). from, to는 Date
// 로그인 토큰은 apiFetch가 붙인다 (없으면 서버가 401)
export async function getActionsInRange(from, to) {
  const query = new URLSearchParams({ from: from.toISOString(), to: to.toISOString() })
  const rows = await apiFetch(`/actions?${query}`)
  return rows.map(toAction)
}
