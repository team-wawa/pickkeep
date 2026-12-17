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
