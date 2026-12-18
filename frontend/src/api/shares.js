// 공유 관련 서버 호출.
import { apiFetch } from './client'

// 서버 응답 1건 → 홈 "공유 중인 공지" 카드 모양. 서버 모양이 바뀌면 이 함수만 고친다. (PRD 12.4)
function toMyShare(row) {
  const next = row.next_action
  return {
    captureId: row.capture_id,
    title: row.title,
    url: row.url,
    nextAction: next
      ? { title: next.title, datetime: next.datetime, allDay: Boolean(next.all_day) }
      : null,
    // 완료한 사람이 있는 행동만 (없는 행동까지 다 쓰면 카드가 길어짐)
    counts: (row.actions ?? [])
      .filter((a) => a.done > 0)
      .map((a) => ({ label: a.title, done: a.done, capacity: a.capacity ?? null })),
  }
}

// 내가 공유 중인 공지 목록 (홈 "공유 중인 공지"). 최근에 공유한 공지부터
export async function getMyShares() {
  const rows = await apiFetch('/shares')
  return rows.map(toMyShare)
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
    note: row.note ?? '', // 장소 · 준비물을 한 줄로 (서버가 만들어 보냄)
    capacity: row.capacity ?? null, // 참여 가능 인원 (없으면 null)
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

// 닉네임으로 행동 1개의 완료 체크 / 해제. 성공하면 그 행동의 체크한 닉네임 목록을 돌려준다
// 인원이 다 찼으면 error.status 가 409
export async function checkSharedAction(token, { actionId, nickname, done }) {
  const res = await fetch(`${API_URL}/share/${encodeURIComponent(token)}/check`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action_id: actionId, nickname, done }),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    const error = new Error(
      typeof body.detail === 'string' ? body.detail : `서버 오류 (${res.status})`,
    )
    error.status = res.status
    throw error
  }
  const body = await res.json()
  return body.checked_by ?? []
}
