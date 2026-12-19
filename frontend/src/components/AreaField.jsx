import { useEffect, useMemo, useState } from 'react'
import { getPlaces } from '../api/places'
import { areaKey } from '../utils/area'
import './AreaField.css'

// 동네 칸 (직접 등록의 약속·장소에서 같이 쓴다)
// - "저장 장소에 있는 동네" 이름표를 누르면 동네 칸에 채운다
// - "성수"·"성수동"·"성수역"은 같은 동네로 보고 이름표도 하나만 (utils/area.js, #124)
export default function AreaField({ value, onChange }) {
  const areas = useSavedAreas()
  const currentKey = areaKey(value)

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
            {areas.map((a) => {
              const on = Boolean(currentKey) && currentKey === a.key
              return (
                <button
                  key={a.key}
                  type="button"
                  className={`chip${on ? ' is-on' : ''}`}
                  aria-pressed={on}
                  onClick={() => onChange(a.name)}
                >
                  {a.name}
                </button>
              )
            })}
          </div>
        </div>
      )}
    </>
  )
}

// 저장 장소에 붙은 동네들 [{ key: 비교용, name: 보여 줄 이름 }]. 같은 동네는 처음 나온 이름 하나만
// 못 불러와도 입력은 막지 않는다
function useSavedAreas() {
  const [places, setPlaces] = useState([])
  useEffect(() => {
    getPlaces()
      .then(setPlaces)
      .catch(() => setPlaces([]))
  }, [])
  return useMemo(() => {
    const byKey = new Map()
    for (const p of places) {
      const key = p.areaKey || areaKey(p.areaTag)
      if (key && !byKey.has(key)) byKey.set(key, { key, name: (p.areaTag || key).trim() })
    }
    return [...byKey.values()]
  }, [places])
}
