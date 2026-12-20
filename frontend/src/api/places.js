// 저장 장소(place 원본) 관련 서버 호출.
// 서버 응답 모양이 바뀌면 이 파일의 toPlace()만 고치면 된다. 화면은 toPlace()가 만든 값만 쓴다.
import { apiFetch } from './client'
import { saveManualCapture } from './manual'
import { areaKey } from '../utils/area'

// 서버 응답 1건 → 화면에서 쓰는 모양
function toPlace(row) {
  return {
    captureId: row.id ?? row.capture_id,
    title: row.title ?? '',
    areaTag: row.area_tag ?? null, // 동네 이름. 없으면 null
    areaKey: row.area_key ?? areaKey(row.area_tag), // 비교용 동네 ("성수동" → "성수")
    location: row.location ?? null, // 주소 (방문 행동의 location). 없으면 null
    // 화면에 보여 줄 주소. 일정에서 담은 장소는 이름과 주소가 같아서, 같으면 두 번 보이지 않게 null
    address: row.location && row.location !== row.title ? row.location : null,
    savedAt: row.created_at,
  }
}

// 일정에 적힌 장소를 저장 장소로 담는다 (POST /captures/manual, 종류 place). (#160)
// 일정의 장소는 "강남역 11번 출구 앞 고깃집"처럼 이름과 위치가 한 줄이라, 이름과 주소에 같은 글자를 넣는다
// (주소가 있어야 [지도에서 보기]가 일정 카드와 같은 검색어로 열린다)
// from: 어느 일정에서 담았는지 (설명에 적어 둔다)
export async function savePlaceFromAction({ location, areaTag, from }) {
  const name = location.trim()
  return saveManualCapture({
    category: 'place',
    title: name.slice(0, 200),
    description: from ? `'${from}' 일정에서 담은 장소예요`.slice(0, 2000) : '',
    areaTag: areaTag || null,
    todos: [
      {
        title: `${name.slice(0, 196)} 가보기`,
        actionType: 'visit',
        date: '',
        time: '',
        allDay: false,
        location: name.slice(0, 300),
      },
    ],
  })
}

// 동네 근처 맛집·카페 (GET /places/nearby). kind: 'food'(맛집) | 'cafe'(카페)
// 돌려주는 값 { enabled, places: [{ id, name, category, address, url }] }
// enabled 가 false 면 서버에 카카오 키가 없는 것. 화면은 카카오맵 링크만 보여 준다
export async function getNearbyPlaces(area, kind) {
  const params = new URLSearchParams({ area, kind })
  const body = await apiFetch(`/places/nearby?${params}`)
  return { enabled: Boolean(body?.enabled), places: body?.places ?? [] }
}

// 근처에서 찾은 장소(getNearbyPlaces 의 1건)를 저장 장소로 담는다. areaTag: 찾을 때 쓴 동네
export async function saveFoundPlace({ place, areaTag }) {
  const name = place.name.trim()
  return saveManualCapture({
    category: 'place',
    title: name.slice(0, 200),
    description: [place.category, '근처에서 찾아 저장한 장소예요'].filter(Boolean).join(' · '),
    areaTag: areaTag || null,
    todos: [
      {
        title: `${name.slice(0, 196)} 가보기`,
        actionType: 'visit',
        date: '',
        time: '',
        allDay: false,
        location: (place.address || '').slice(0, 300),
      },
    ],
  })
}

// 저장한 장소 전체 (PRD GET /places). 동네별로 묶는 건 화면에서 한다
export async function getPlaces() {
  const rows = await apiFetch('/places')
  return rows.map(toPlace)
}
