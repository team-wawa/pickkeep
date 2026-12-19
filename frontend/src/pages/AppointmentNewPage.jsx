import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import BackButton from '../components/BackButton'
import { useGoBack } from '../hooks/useGoBack'
import { createAppointment } from '../api/appointments'
import { getPlaces } from '../api/places'
import { paths } from '../routes'
import { areaKey } from '../utils/area'
import './AppointmentNewPage.css'

// 약속 등록 (US-10). 모양은 docs/design/screens/15-appointment-new.png
// 입력: 제목(선택), 날짜, 시간, 동네(선택). 제목이나 동네 중 하나는 있어야 저장
// - 날짜는 주소의 ?date=YYYY-MM-DD 로 채울 수 있다 (캘린더 [이 날 약속 추가], US-22). 없거나 틀리면 오늘
// - 제목을 비우면 "성수에서 약속"처럼 동네로 만든다
// - "저장 장소에 있는 동네" 이름표를 누르면 동네 칸에 채운다
// 저장 후: 동네를 적었으면 같은 동네의 저장 장소를 추천으로 보여준다 → [확인]을 누르면 이전 화면
//          동네가 없으면 바로 이전 화면
function todayText() {
  const d = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

// 주소로 받은 날짜가 실제 있는 날짜면 그대로, 아니면 오늘 (2026-02-30 같은 값은 버린다)
function initialDate(param) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(param ?? '')) return todayText()
  const [y, m, d] = param.split('-').map(Number)
  const date = new Date(y, m - 1, d)
  const valid = date.getFullYear() === y && date.getMonth() === m - 1 && date.getDate() === d
  return valid ? param : todayText()
}

export default function AppointmentNewPage() {
  const [searchParams] = useSearchParams()
  const goBack = useGoBack(paths.add)
  const [title, setTitle] = useState('')
  const [date, setDate] = useState(() => initialDate(searchParams.get('date')))
  const [time, setTime] = useState('')
  const [area, setArea] = useState('')
  const [places, setPlaces] = useState([])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(null) // 저장 끝난 동네 이름

  // 저장 장소를 못 불러와도 입력은 막지 않는다
  useEffect(() => {
    getPlaces()
      .then(setPlaces)
      .catch(() => setPlaces([]))
  }, [])

  const areas = useMemo(() => [...new Set(places.map((p) => p.areaTag).filter(Boolean))], [places])
  const trimmedArea = area.trim()
  const trimmedTitle = title.trim()
  const canSave = Boolean(date) && Boolean(trimmedTitle || trimmedArea) && !saving

  async function handleSubmit(e) {
    e.preventDefault()
    if (!canSave) return
    setSaving(true)
    setError('')
    try {
      await createAppointment({
        title: trimmedTitle || `${trimmedArea}에서 약속`,
        date,
        time,
        areaTag: trimmedArea || null,
      })
      if (trimmedArea) setSaved(trimmedArea)
      else goBack()
    } catch {
      setError('저장하지 못했어요')
    } finally {
      setSaving(false)
    }
  }

  if (saved) {
    // "성수동"으로 약속해도 "성수"에 저장한 장소를 추천한다 (utils/area.js)
    const nearby = places.filter((p) => (p.areaKey || areaKey(p.areaTag)) === areaKey(saved))
    return <Recommend area={saved} places={nearby} />
  }

  return (
    <form className="app appt-page stack" onSubmit={handleSubmit}>
      <BackButton fallback={paths.add} />
      <h1 className="page-title">약속 등록</h1>
      <p className="muted">
        날짜·시간·동네를 적으면 같은 동네에 저장해 둔 장소를 바로 추천해 드려요.
      </p>

      <label className="field">
        <span>제목 (선택)</span>
        <input
          className="input"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="예: 민지와 저녁 · 비우면 '성수에서 약속'"
          maxLength={200}
        />
      </label>

      <div className="appt-row">
        <label className="field">
          <span>날짜</span>
          <input
            className="input"
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            required
          />
        </label>
        <label className="field">
          <span>시간</span>
          <input
            className="input"
            type="time"
            value={time}
            onChange={(e) => setTime(e.target.value)}
          />
        </label>
      </div>

      <label className="field">
        <span>동네 (선택)</span>
        <input
          className="input"
          value={area}
          onChange={(e) => setArea(e.target.value)}
          placeholder="예: 성수"
          maxLength={50}
        />
      </label>

      {areas.length > 0 && (
        <div className="stack">
          <span className="muted">저장 장소에 있는 동네</span>
          <div className="appt-chips">
            {areas.map((a) => (
              <button key={a} type="button" className="chip" onClick={() => setArea(a)}>
                {a}
              </button>
            ))}
          </div>
        </div>
      )}

      {!trimmedTitle && !trimmedArea && (
        <p className="muted">제목이나 동네 중 하나는 적어야 저장할 수 있어요</p>
      )}
      {error && <p className="appt-error">{error}</p>}

      <button type="submit" className="btn btn-primary appt-submit" disabled={!canSave}>
        {saving ? '저장하는 중…' : error ? '다시 시도' : '약속 저장하기'}
      </button>
    </form>
  )
}

// 저장 뒤 화면: 같은 동네 저장 장소 추천
function Recommend({ area, places }) {
  return (
    <div className="app appt-page stack">
      <h1 className="page-title">약속을 저장했어요</h1>
      <h2 className="section-title">
        <span className="badge">{area}</span> 저장 장소 추천
      </h2>

      {places.length === 0 ? (
        <div className="empty">이 동네에 저장한 장소가 없어요</div>
      ) : (
        places.map((p) => (
          <div key={p.captureId} className="card appt-place">
            <span className="appt-place-body">
              <span className="card-title">{p.title}</span>
              {p.location && <span className="muted">{p.location}</span>}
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

      <BackConfirm />
    </div>
  )
}

// 카카오맵 검색어: 주소가 있으면 주소, 없으면 "동네 이름"
function mapQuery(place, area) {
  return place.location || `${area} ${place.title}`
}

function BackConfirm() {
  const goBack = useGoBack(paths.add)
  return (
    <button type="button" className="btn btn-primary appt-submit" onClick={goBack}>
      확인
    </button>
  )
}
