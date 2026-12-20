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
    captureCategory: row.captures?.category ?? null, // 원본 종류 (notice, gifticon …). 쿠폰 고르기에 씀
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

// 날짜가 없고 아직 안 끝낸 행동 목록 (홈 "날짜 없는 할 일"). 최근에 만든 것부터
// 장소의 "가보기"(visit)는 저장 장소 탭에서 보므로 서버가 빼고 보낸다
export async function getUndatedActions() {
  const rows = await apiFetch('/actions/undated')
  return rows.map(toAction)
}

// ---------- 원본 상세 ----------

// 서버 응답 1건 → 원본 상세 행동 카드용 (목록용 toAction + 상세 칸)
export function toActionDetail(row) {
  return {
    ...toAction(row),
    evidence: row.evidence ?? '',
    leadTimeReason: row.lead_time_reason ?? '',
    quickActions: row.quick_actions ?? [], // [{ type: link|copy|call, label, value }]
    requirements: row.requirements ?? [],
    editedByUser: Boolean(row.edited_by_user),
    capacity: row.capacity ?? null, // 참여 가능 인원. null이면 제한 없음
  }
}

// 화면 값 → 서버로 보낼 칸 이름
const TO_SERVER = {
  title: 'title',
  type: 'action_type',
  datetime: 'datetime',
  allDay: 'all_day',
  location: 'location',
  status: 'status',
  editedByUser: 'edited_by_user',
  capacity: 'capacity',
  leadTimeMinutes: 'lead_time_minutes',
  requirements: 'requirements',
  confidence: 'confidence',
}

function toServer(values) {
  const body = {}
  for (const [key, value] of Object.entries(values)) {
    if (TO_SERVER[key]) body[TO_SERVER[key]] = value
  }
  return body
}

// 행동 수정·완료 체크 (PRD 12장 PATCH /actions/{id})
// changes: 바꿀 값만. 예) { status: 'done' }, { editedByUser: true }, { capacity: 25 }
export async function updateAction(id, changes) {
  const body = toServer(changes)
  const row = await apiFetch(`/actions/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  return toActionDetail(row)
}

// 행동 추가 (POST /captures/{id}/actions). values: updateAction과 같은 이름 (title, type, datetime …)
export async function createAction(captureId, values) {
  const row = await apiFetch(`/captures/${captureId}/actions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(toServer(values)),
  })
  return toActionDetail(row)
}

// 행동 삭제 (DELETE /actions/{id}). 예약된 알림도 함께
export async function deleteAction(id) {
  await apiFetch(`/actions/${id}`, { method: 'DELETE' })
}
