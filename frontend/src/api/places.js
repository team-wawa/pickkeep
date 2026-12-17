// 저장 장소(place 원본) 관련 서버 호출.
// 서버 응답 모양이 바뀌면 이 파일의 toPlace()만 고치면 된다. 화면은 toPlace()가 만든 값만 쓴다.
import { apiFetch } from './client'

// 서버 응답 1건 → 화면에서 쓰는 모양
function toPlace(row) {
  return {
    captureId: row.id ?? row.capture_id,
    title: row.title ?? '',
    areaTag: row.area_tag ?? null, // 동네 이름. 없으면 null
    savedAt: row.created_at,
  }
}

// 저장한 장소 전체 (PRD GET /places). 동네별로 묶는 건 화면에서 한다
export async function getPlaces() {
  const rows = await apiFetch('/places')
  return rows.map(toPlace)
}
