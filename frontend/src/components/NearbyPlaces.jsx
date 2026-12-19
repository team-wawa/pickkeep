import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getPlaces } from '../api/places'
import { paths } from '../routes'
import { areaKey } from '../utils/area'
import './NearbyPlaces.css'

// 분석으로 만든 약속에도 같은 동네 저장 장소를 추천한다 (US-10, #124)
// - 원본 상세에서, 동네(area_tag)가 있고 약속·참석 일정이 있는 원본에만 보인다
// - "성수역"·"성수동"·"성수"는 같은 동네로 본다 (utils/area.js)
// - 추천할 장소가 없거나 불러오지 못하면 아무것도 안 보여 준다 (원본 상세를 방해하지 않게)
const MEET_TYPES = ['appointment', 'event']

export function shouldRecommend(capture) {
  return (
    capture.category !== 'place' &&
    Boolean(areaKey(capture.areaTag)) &&
    capture.actions.some((a) => MEET_TYPES.includes(a.type))
  )
}

export default function NearbyPlaces({ capture }) {
  const [places, setPlaces] = useState([])
  const key = areaKey(capture.areaTag)

  useEffect(() => {
    let alive = true
    getPlaces()
      .then((list) => alive && setPlaces(list))
      .catch(() => alive && setPlaces([]))
    return () => {
      alive = false
    }
  }, [])

  const nearby = places.filter(
    (p) => p.captureId !== capture.id && (p.areaKey || areaKey(p.areaTag)) === key,
  )
  if (nearby.length === 0) return null

  return (
    <section className="stack nearby">
      <h2 className="section-title">
        <span className="badge">{capture.areaTag}</span> 저장해 둔 장소
      </h2>
      {nearby.map((p) => (
        <div key={p.captureId} className="card nearby-place">
          <Link to={paths.capture(p.captureId)} className="nearby-body">
            <span className="card-title">{p.title}</span>
            {p.location && <span className="muted">{p.location}</span>}
          </Link>
          <a
            className="chip"
            href={`https://map.kakao.com/link/search/${encodeURIComponent(mapQuery(p, capture))}`}
            target="_blank"
            rel="noopener noreferrer"
          >
            지도에서 보기
          </a>
        </div>
      ))}
    </section>
  )
}

// 카카오맵 검색어: 주소가 있으면 주소, 없으면 동네 + 장소 이름
function mapQuery(place, capture) {
  return place.location || `${capture.areaTag} ${place.title}`
}
