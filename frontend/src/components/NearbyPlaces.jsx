import { Link } from 'react-router-dom'
import { paths } from '../routes'
import { areaKey } from '../utils/area'
import { findSavedPlace, mapSearchUrl } from '../utils/places'
import './NearbyPlaces.css'

// 분석으로 만든 약속에도 같은 동네 저장 장소를 추천한다 (US-10, #124)
// - 원본 상세에서, 동네(area_tag)가 있고 약속·참석 일정이 있는 원본에만 보인다
// - "성수역"·"성수동"·"성수"는 같은 동네로 본다 (utils/area.js)
// - 같은 동네에 저장한 장소가 없으면 없다고 알려 주고 [장소 저장하기]로 보낸다 (#161)
//   (아무것도 안 보이면 추천 기능이 없는 것처럼 보여서)
// - 맨 아래 [맛집 찾기]·[카페 찾기]: 저장한 곳이 아니라 새로 찾을 때. 카카오맵 검색으로 보낸다 (API 키 없음)
// 사람을 만나러 가는 일정. 이 일정의 장소만 [저장 장소에 담기]를 보여 준다 (CapturePage, #160)
export const MEET_TYPES = ['appointment', 'event']
const FIND_WORDS = ['맛집', '카페']

export function shouldRecommend(capture) {
  return (
    capture.category !== 'place' &&
    Boolean(areaKey(capture.areaTag)) &&
    capture.actions.some((a) => MEET_TYPES.includes(a.type))
  )
}

// places: 저장 장소 전체. 아직 못 불러왔으면 null (목록 칸만 비워 두고 찾기 버튼은 보여 준다)
export default function NearbyPlaces({ capture, places }) {
  const key = areaKey(capture.areaTag)
  // 이 일정에서 담은 장소는 이 일정에 다시 추천하지 않는다 (바로 위 카드에 이미 있는 장소)
  const own = capture.actions
    .map((a) => findSavedPlace(places ?? [], a.location)?.captureId)
    .filter(Boolean)
  const nearby = places?.filter(
    (p) =>
      p.captureId !== capture.id &&
      !own.includes(p.captureId) &&
      (p.areaKey || areaKey(p.areaTag)) === key,
  )

  return (
    <section className="stack nearby">
      <h2 className="section-title">
        <span className="badge">{capture.areaTag}</span> 저장해 둔 장소
      </h2>

      {nearby?.length === 0 && (
        <div className="empty stack">
          {/* 이 일정의 장소를 방금 담았으면 "없어요"가 틀린 말이 되므로 "다른 장소"로 */}
          <span>이 동네에 저장한 {own.length > 0 ? '다른 ' : ''}장소가 없어요</span>
          <Link className="chip nearby-center" to={paths.placeNew(capture.areaTag)}>
            장소 저장하기
          </Link>
        </div>
      )}

      {nearby?.map((p) => (
        <div key={p.captureId} className="card nearby-place">
          <Link to={paths.capture(p.captureId)} className="nearby-body">
            <span className="card-title">{p.title}</span>
            {p.address && <span className="muted">{p.address}</span>}
          </Link>
          <a
            className="chip"
            href={mapSearchUrl(mapQuery(p, capture))}
            target="_blank"
            rel="noopener noreferrer"
          >
            지도에서 보기
          </a>
        </div>
      ))}

      <FindNearby area={capture.areaTag} />
    </section>
  )
}

// 근처에서 새로 찾기: [맛집 찾기] [카페 찾기]. 약속 저장 뒤 추천 화면에서도 같이 쓴다
export function FindNearby({ area }) {
  return (
    <div className="nearby-find">
      <span className="muted">근처에서 새로 찾기</span>
      {FIND_WORDS.map((word) => (
        <a
          key={word}
          className="chip"
          href={mapSearchUrl(`${area} ${word}`)}
          target="_blank"
          rel="noopener noreferrer"
        >
          {word} 찾기
        </a>
      ))}
    </div>
  )
}

// 카카오맵 검색어: 주소가 있으면 주소, 없으면 동네 + 장소 이름
function mapQuery(place, capture) {
  return place.location || `${capture.areaTag} ${place.title}`
}
