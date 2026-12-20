import { useCallback, useEffect, useState } from 'react'
import { useGoBack } from '../hooks/useGoBack'
import { getPlaces } from '../api/places'
import { paths } from '../routes'
import { areaKey } from '../utils/area'
import AreaField from './AreaField'
import NearbySearch from './NearbySearch'
import './AppointmentFields.css'

// 직접 입력 화면에서 종류를 "약속"으로 고르면 나오는 칸 (US-10). 모양은 docs/design/screens/15-appointment-new.png
// 입력: 날짜, 시간, 동네(선택). 제목은 직접 입력 화면의 제목 칸을 같이 쓴다
export function AppointmentFields({ date, time, area, onChange }) {
  return (
    <>
      <div className="appt-row">
        <label className="field">
          <span className="manual-label">날짜</span>
          <input
            className="input"
            type="date"
            value={date}
            onChange={(e) => onChange({ date: e.target.value })}
            required
          />
        </label>
        <label className="field">
          <span className="manual-label">시간</span>
          <input
            className="input"
            type="time"
            value={time}
            onChange={(e) => onChange({ time: e.target.value })}
          />
        </label>
      </div>

      <AreaField value={area} onChange={(v) => onChange({ area: v })} />
    </>
  )
}

// 약속 저장 뒤 화면: 같은 동네 저장 장소 추천. [확인]을 누르면 이전 화면
// - "성수동"으로 약속해도 "성수"에 저장한 장소를 추천한다 (utils/area.js, #124)
export function AppointmentRecommend({ area }) {
  const goBack = useGoBack(paths.add)
  const [places, setPlaces] = useState(null)

  // 같은 동네 저장 장소를 불러온다. 근처에서 찾은 장소를 저장한 뒤에도 다시 부른다
  const load = useCallback(() => {
    const key = areaKey(area)
    getPlaces()
      .then((list) => setPlaces(list.filter((p) => (p.areaKey || areaKey(p.areaTag)) === key)))
      .catch(() => setPlaces([]))
  }, [area])

  useEffect(() => {
    load()
  }, [load])

  return (
    <div className="app stack">
      <h1 className="page-title">약속을 저장했어요</h1>
      <h2 className="section-title">
        <span className="badge">{area}</span> 저장 장소 추천
      </h2>

      {places === null ? (
        <div className="muted">불러오는 중…</div>
      ) : places.length === 0 ? (
        <div className="empty">이 동네에 저장한 장소가 없어요</div>
      ) : (
        places.map((p) => (
          <div key={p.captureId} className="card appt-place">
            <span className="appt-place-body">
              <span className="card-title">{p.title}</span>
              {p.address && <span className="muted">{p.address}</span>}
            </span>
            <a
              className="chip"
              href={`https://map.kakao.com/link/search/${encodeURIComponent(mapQuery(p, area))}`}
              target="_blank"
              rel="noopener noreferrer"
            >
              지도에서 보기
            </a>
          </div>
        ))
      )}

      <NearbySearch area={area} saved={places} onSaved={load} replace />

      <button type="button" className="btn btn-primary appt-submit" onClick={goBack}>
        확인
      </button>
    </div>
  )
}

// 카카오맵 검색어: 주소가 있으면 주소, 없으면 "동네 이름"
function mapQuery(place, area) {
  return place.location || `${area} ${place.title}`
}
