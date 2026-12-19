// 공유한 사람이 보는 현황판 (원본 상세). 공유받은 사람 화면은 api/shares.js
// 서버 응답 모양이 바뀌면 이 파일의 toShareStatus()만 고치면 된다.
import { apiFetch } from './client'

// 서버 응답 → 화면에서 쓰는 모양
// 응답: PRD 12.2 { url, include_account, checks: [{ action_id, nickname, done? }] }
function toShareStatus(row) {
  const doneByAction = {}
  const everyone = new Set()
  // 체크를 푼 사람(done: false)은 완료로 세지 않는다
  for (const check of (row.checks ?? []).filter((c) => c.done !== false)) {
    doneByAction[check.action_id] = [...(doneByAction[check.action_id] ?? []), check.nickname]
    everyone.add(check.nickname)
  }
  return {
    url: row.url ?? '',
    doneByAction, // { 행동 id: [완료한 닉네임] }
    everyone: [...everyone], // 무엇이든 하나라도 체크한 사람
  }
}

// 현황판 (PRD 12장 GET /captures/{id}/share)
// 공유 안 한 공지이거나 불러오지 못하면 null → 원본 상세는 "공유 안 함"으로 보여 준다
// (현황판 때문에 원본 상세 전체가 안 열리면 안 되므로)
export async function getShareStatus(captureId) {
  try {
    return toShareStatus(await apiFetch(`/captures/${captureId}/share`))
  } catch {
    return null
  }
}

// 공유 링크 만들기 (PRD 12장 POST /captures/{id}/share)
// includeAccount: 계좌번호도 함께 보여 줄지. 예상한 응답: { url }
export async function createShare(captureId, { includeAccount }) {
  const row = await apiFetch(`/captures/${captureId}/share`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ include_account: includeAccount }),
  })
  return { url: row.url }
}
