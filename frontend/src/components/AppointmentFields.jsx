import { useEffect, useState } from 'react'
import { useGoBack } from '../hooks/useGoBack'
import { getPlaces } from '../api/places'
import { paths } from '../routes'
import AreaField from './AreaField'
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
export function AppointmentRecommend({ area }) {
  const goBack = useGoBack(paths.add)
  const [places, setPlaces] = useState(null)

  useEffect(() => {
    getPlaces()
      .then((list) => setPlaces(list.filter((p) => p.areaTag === area)))
      .catch(() => setPlaces([]))
  }, [area])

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
            <span className="card-title">{p.title}</span>
            <a
              className="chip"
              href={`https://map.kakao.com/link/search/${encodeURIComponent(`${area} ${p.title}`)}`}
              target="_blank"
              rel="noopener noreferrer"
            >
              지도에서 보기
            </a>
          </div>
        ))
      )}

      <button type="button" className="btn btn-primary appt-submit" onClick={goBack}>
        확인
      </button>
    </div>
  )
}
