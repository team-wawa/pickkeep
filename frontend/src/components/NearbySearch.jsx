import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getNearbyPlaces, saveFoundPlace } from '../api/places'
import { paths } from '../routes'
import { areaKey } from '../utils/area'
import { findSavedPlace, mapSearchUrl } from '../utils/places'

// 근처에서 새로 찾기 (#165): 저장해 둔 곳이 아니라, 그 동네의 맛집·카페를 새로 찾는다.
// 약속 상세의 추천 칸(NearbyPlaces)과 약속 저장 뒤 화면(AppointmentRecommend)이 같이 쓴다.
// - 서버에 카카오 키가 있으면: 앱 안에 목록을 보여 주고, 가게마다 [저장]으로 저장 장소에 넣는다
// - 키가 없거나 검색이 실패하면: 카카오맵 검색 링크([맛집 찾기]·[카페 찾기])만 보여 준다
// - [직접 적어 저장]: 목록에 없는 곳(지도에서 더 찾은 곳)을 직접 적어 저장 (동네가 채워진 장소 등록 화면)
const KINDS = [
  { key: 'food', word: '맛집' },
  { key: 'cafe', word: '카페' },
]

// 한 번 찾은 결과는 기억해 둔다 (화면을 오가거나 맛집·카페를 바꿀 때 다시 부르지 않게). "동네|종류" → 목록
const found = new Map()

// area: 동네 이름
// saved: 저장 장소 목록 (이미 저장한 곳은 [저장됨]으로 보여 준다). 아직 못 불러왔으면 null
// onSaved(): 장소를 저장한 뒤 부른다 (부모가 저장 장소 목록을 다시 불러오게)
// replace: [직접 적어 저장]으로 갈 때 지금 화면을 방문 기록에서 바꿔치기한다.
//   약속 저장 뒤 화면에서 쓴다. 안 그러면 장소를 저장하고 돌아올 때 빈 약속 입력 칸으로 돌아온다
export default function NearbySearch({ area, saved, onSaved, replace = false }) {
  const [kind, setKind] = useState('food')
  // status: loading(찾는 중) | done(목록 있음) | off(검색 꺼짐·실패 → 링크만)
  const [state, setState] = useState({ status: 'loading', places: [] })
  const [savingId, setSavingId] = useState(null)
  const [savedHere, setSavedHere] = useState({}) // 이 화면에서 방금 저장한 곳: 카카오 장소 id → 원본 id
  const [notice, setNotice] = useState('')

  useEffect(() => {
    const cacheKey = `${area}|${kind}`
    if (found.has(cacheKey)) {
      setState({ status: 'done', places: found.get(cacheKey) })
      return
    }
    let alive = true
    setState({ status: 'loading', places: [] })
    getNearbyPlaces(area, kind)
      .then(({ enabled, places }) => {
        if (!alive) return
        if (!enabled) return setState({ status: 'off', places: [] })
        found.set(cacheKey, places)
        setState({ status: 'done', places })
      })
      .catch(() => alive && setState({ status: 'off', places: [] }))
    return () => {
      alive = false
    }
  }, [area, kind])

  async function save(place) {
    setSavingId(place.id)
    setNotice('')
    try {
      const result = await saveFoundPlace({ place, areaTag: area })
      setSavedHere((prev) => ({ ...prev, [place.id]: result?.capture_id }))
      onSaved?.()
    } catch {
      setNotice('저장하지 못했어요. 잠시 뒤 다시 해 주세요')
    } finally {
      setSavingId(null)
    }
  }

  const saveLink = (
    <Link className="chip" to={paths.placeNew(area)} replace={replace}>
      직접 적어 저장
    </Link>
  )

  if (state.status === 'off') {
    return (
      <div className="nearby-find">
        <span className="muted">근처에서 새로 찾기</span>
        {KINDS.map((k) => (
          <a
            key={k.key}
            className="chip"
            href={mapSearchUrl(`${area} ${k.word}`)}
            target="_blank"
            rel="noopener noreferrer"
          >
            {k.word} 찾기
          </a>
        ))}
        {saveLink}
      </div>
    )
  }

  const word = KINDS.find((k) => k.key === kind).word
  // 같은 동네에 저장해 둔 장소만 본다 (다른 동네의 같은 이름 가게를 [저장됨]으로 보이지 않게)
  const savedNearby = (saved ?? []).filter(
    (p) => (p.areaKey || areaKey(p.areaTag)) === areaKey(area),
  )

  return (
    <div className="stack nearby-search">
      <div className="nearby-find">
        <span className="muted">근처에서 새로 찾기</span>
        {KINDS.map((k) => (
          <button
            key={k.key}
            type="button"
            className={`chip${k.key === kind ? ' is-on' : ''}`}
            aria-pressed={k.key === kind}
            onClick={() => setKind(k.key)}
          >
            {k.word}
          </button>
        ))}
      </div>

      {state.status === 'loading' && (
        <div className="muted">
          <span className="spinner" aria-hidden="true" /> 찾는 중…
        </div>
      )}
      {state.status === 'done' && state.places.length === 0 && (
        <div className="muted">
          {area} 근처에서 찾은 {word}이 없어요
        </div>
      )}

      {state.places.map((p) => {
        const savedId = savedHere[p.id] || findSavedPlace(savedNearby, p.name)?.captureId
        return (
          <div key={p.id} className="card nearby-place">
            <a
              className="nearby-body"
              href={p.url || mapSearchUrl(`${area} ${p.name}`)}
              target="_blank"
              rel="noopener noreferrer"
            >
              <span className="card-title">{p.name}</span>
              <span className="muted">{[p.category, p.address].filter(Boolean).join(' · ')}</span>
            </a>
            {savedId ? (
              <Link className="chip" to={paths.capture(savedId)}>
                저장됨 ›
              </Link>
            ) : (
              <button
                type="button"
                className="chip"
                disabled={savingId !== null}
                onClick={() => save(p)}
              >
                {savingId === p.id ? '저장 중…' : '저장'}
              </button>
            )}
          </div>
        )
      })}
      {notice && <div className="muted">{notice}</div>}

      <div className="nearby-find">
        <a
          className="chip"
          href={mapSearchUrl(`${area} ${word}`)}
          target="_blank"
          rel="noopener noreferrer"
        >
          카카오맵에서 더 보기
        </a>
        {saveLink}
      </div>
    </div>
  )
}
