// 공유 관련 서버 호출.

// 내가 공유 중인 공지 목록 (홈 "공유 중인 공지")
// TODO: 서버에 목록 API가 생기면 여기만 채운다. 그 전까지는 빈 목록 → 홈에 "공유 중인 공지가 없어요"로 보인다.
// 화면이 쓰는 모양:
// [{ captureId, title, nextAction: { title, datetime } | null, counts: [{ label, done }] }]
export async function getMyShares() {
  return []
}

// ---------- 공유 열람 (로그인 없이 링크 토큰으로만) ----------
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// 서버 응답 1건 → 화면에서 쓰는 모양. 서버 모양이 바뀌면 이 함수만 고친다.
function toSharedAction(row) {
  return {
    id: row.id,
    type: row.action_type,
    title: row.title,
    datetime: row.datetime ?? null,
    allDay: Boolean(row.all_day),
    requirements: Array.isArray(row.requirements) ? row.requirements.filter((r) => typeof r === 'string') : [], // 준비물·조건
    quickActions: row.quick_actions ?? [],
    checkedBy: row.checked_by ?? [], // 완료 체크한 사람들의 닉네임
  }
}

// 공유 페이지 내용 (원본 이미지·근거 문장·주최자는 서버가 빼고 보낸다)
// 못 찾거나 만료된 링크면 error.status 가 404 또는 410
export async function getSharedPage(token) {
  const res = await fetch(`${API_URL}/share/${encodeURIComponent(token)}`)
  if (!res.ok) {
    const error = new Error(`서버 오류 (${res.status})`)
    error.status = res.status
    throw error
  }
  const body = await res.json()
  return {
    title: body.title,
    summary: body.summary ?? '',
    actions: (body.actions ?? []).map(toSharedAction),
  }
}

// 닉네임으로 행동 1개의 완료 체크 / 해제
export async function checkSharedAction(token, { actionId, nickname, done }) {
  const res = await fetch(`${API_URL}/share/${encodeURIComponent(token)}/check`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action_id: actionId, nickname, done }),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `서버 오류 (${res.status})`)
  }
}
