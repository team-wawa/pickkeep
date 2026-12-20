// 원본(captures) 관련 서버 호출.
// 서버 응답 모양이 바뀌면 이 파일의 toCapture()만 고치면 된다.
import { apiFetch } from './client'
import { toActionDetail } from './actions'

// 서버 응답 → 화면에서 쓰는 모양
function toCapture(row) {
  return {
    id: row.id,
    category: row.category ?? 'other', // notice, chat, gifticon, ticket, place, other
    title: row.title ?? '',
    summary: row.summary ?? '',
    organizer: row.organizer ?? null,
    areaTag: row.area_tag ?? null,
    warnings: row.warnings ?? [],
    inputType: row.input_type ?? 'image', // image(캡처) / text(붙여넣은 글) / manual(직접 등록)
    rawText: row.raw_text ?? null, // 붙여넣은 원문 (텍스트로 분석한 원본)
    imageUrl: row.image_url ?? null, // 원본 이미지 주소 (서버가 Storage 경로를 볼 수 있는 주소로 바꿔서 보냄)
    createdAt: row.created_at,
    actions: (row.actions ?? []).map(toActionDetail),
  }
}

// 원본 + 행동 상세 (PRD 12장 GET /captures/{id})
export async function getCapture(id) {
  return toCapture(await apiFetch(`/captures/${id}`))
}

// 원본 제목·설명 수정 (PATCH /captures/{id}). changes: { title } 또는 { summary }
export async function updateCapture(id, changes) {
  return toCapture(
    await apiFetch(`/captures/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(changes),
    }),
  )
}

// 원본 삭제 (DELETE /captures/{id}). 행동·알림·공유도 함께 지워짐
export async function deleteCapture(id) {
  await apiFetch(`/captures/${id}`, { method: 'DELETE' })
}
