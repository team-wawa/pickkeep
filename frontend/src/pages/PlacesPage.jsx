import { useMemo } from 'react'
import { Link } from 'react-router-dom'
import { usePlaces } from '../hooks/usePlaces'
import { areaColors, areaKey } from '../utils/area'
import { paths } from '../routes'
import './PlacesPage.css'

// 저장 장소 탭 (US-10, US-20). 모양은 docs/design/screens/04-places.png
// 보여주는 데이터: category place 원본을 area_tag(동네)별로 묶은 목록. 이름, 주소, 저장 날짜
// - "성수동"·"성수역"·"성수"는 같은 동네로 묶는다 (utils/area.js)
// - 동네 이름표 + "N곳", 접기·펼치기. 장소가 많은 동네부터
// - 이름표 색은 동네마다 다르다 (#169). 동네 미지정은 회색
// - 동네 태그가 없는 장소는 "동네 미지정"으로 맨 아래에 묶는다
// 실행: [지도에서 보기] = 카카오맵 검색 링크 (API 키 없음). 주소가 있으면 주소로, 없으면 동네 + 이름으로 검색
// 이동: 장소를 누르면 그 장소의 원본 상세
const NO_AREA = '동네 미지정'

export default function PlacesPage() {
  const { places, loading, error, reload } = usePlaces()
  const groups = useMemo(() => groupByArea(places), [places])

  return (
    <div className="places-page stack">
      <h1 className="page-title">저장 장소</h1>

      {loading && <div className="empty">불러오는 중…</div>}

      {error && !loading && (
        <div className="empty">
          장소를 불러오지 못했어요
          <button type="button" className="chip" onClick={reload}>
            다시 시도
          </button>
        </div>
      )}

      {!loading && !error && groups.length === 0 && (
        <div className="empty">저장한 장소가 없어요</div>
      )}

      {!loading && !error && groups.map((g) => <AreaGroup key={g.area} group={g} />)}
    </div>
  )
}

// 동네 하나. 접었다 펼 수 있다
function AreaGroup({ group }) {
  return (
    <details className="fold" open>
      <summary>
        <h2 className="section-title places-area">
          <span className="badge" data-area={group.color}>
            {group.area}
          </span>
          {group.items.length}곳
        </h2>
        <span className="chev" aria-hidden="true" />
      </summary>
      <div className="stack">
        {group.items.map((p) => (
          <PlaceCard key={p.captureId} place={p} area={group.area} />
        ))}
      </div>
    </details>
  )
}

// 장소 1곳. 왼쪽을 누르면 원본 상세, 오른쪽 버튼은 지도 검색
function PlaceCard({ place, area }) {
  const query = place.location || (area === NO_AREA ? place.title : `${area} ${place.title}`)
  return (
    <div className="card place-card">
      <Link to={paths.capture(place.captureId)} className="place-main">
        <span className="place-body">
          <span className="card-title">{place.title}</span>
          {place.address && <span className="muted place-location">{place.address}</span>}
          <span className="muted">{formatSaved(place.savedAt)} 저장</span>
        </span>
      </Link>
      <a
        className="chip"
        href={`https://map.kakao.com/link/search/${encodeURIComponent(query)}`}
        target="_blank"
        rel="noopener noreferrer"
      >
        지도에서 보기
      </a>
    </div>
  )
}

// 동네별로 묶기: 장소 많은 동네 먼저, 같으면 가나다 순. 동네 미지정은 맨 아래.
// 한 동네 안에서는 먼저 저장한 순서
// "성수동"과 "성수"는 같은 묶음으로. 묶음 이름은 짧은 이름(비교용 동네)으로 보여 준다
function groupByArea(places) {
  const map = new Map()
  for (const p of places) {
    const area = p.areaKey || areaKey(p.areaTag) || NO_AREA
    map.set(area, [...(map.get(area) || []), p])
  }
  const groups = [...map.entries()].map(([area, items]) => ({
    area,
    items: [...items].sort((a, b) => new Date(a.savedAt) - new Date(b.savedAt)),
  }))

  // 이름표 색: 먼저 저장한 동네부터 색을 고른다 (새 동네가 생겨도 기존 동네 색은 그대로)
  const named = groups
    .filter((g) => g.area !== NO_AREA)
    .sort(
      (a, b) =>
        new Date(a.items[0].savedAt) - new Date(b.items[0].savedAt) ||
        a.area.localeCompare(b.area, 'ko'),
    )
  const colors = areaColors(named.map((g) => g.area))

  return groups
    .map((g) => ({ ...g, color: colors.get(g.area) ?? 'none' }))
    .sort((a, b) => {
      if (a.area === NO_AREA) return 1
      if (b.area === NO_AREA) return -1
      return b.items.length - a.items.length || a.area.localeCompare(b.area, 'ko')
    })
}

// → "10/14"
function formatSaved(iso) {
  const d = new Date(iso)
  return `${d.getMonth() + 1}/${d.getDate()}`
}
