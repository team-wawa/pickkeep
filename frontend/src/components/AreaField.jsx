import { useEffect, useMemo, useState } from 'react'
import { getPlaces } from '../api/places'
import './AreaField.css'

// 동네 칸 (직접 등록의 약속·장소에서 같이 쓴다)
// - "저장 장소에 있는 동네" 이름표를 누르면 동네 칸에 채운다. 같은 이름으로 적어야 저장 장소 탭에서 묶이고 약속 추천에 걸린다
export default function AreaField({ value, onChange }) {
  const areas = useSavedAreas()

  return (
    <>
      <label className="field">
        <span className="manual-label">동네 (선택)</span>
        <input
          className="input"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="예: 성수"
          maxLength={50}
        />
      </label>

      {areas.length > 0 && (
        <div className="stack">
          <span className="muted">저장 장소에 있는 동네</span>
          <div className="area-chips">
            {areas.map((a) => (
              <button
                key={a}
                type="button"
                className={`chip${value.trim() === a ? ' is-on' : ''}`}
                aria-pressed={value.trim() === a}
                onClick={() => onChange(a)}
              >
                {a}
              </button>
            ))}
          </div>
        </div>
      )}
    </>
  )
}

// 저장 장소에 붙은 동네 이름들. 못 불러와도 입력은 막지 않는다
function useSavedAreas() {
  const [places, setPlaces] = useState([])
  useEffect(() => {
    getPlaces()
      .then(setPlaces)
      .catch(() => setPlaces([]))
  }, [])
  return useMemo(() => [...new Set(places.map((p) => p.areaTag).filter(Boolean))], [places])
}
