import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { deleteCapture, updateCapture } from '../api/captures'
import { savePlaceFromAction } from '../api/places'
import ActionCard from '../components/ActionCard'
import BackButton from '../components/BackButton'
import NearbyPlaces, { MEET_TYPES, shouldRecommend } from '../components/NearbyPlaces'
import { useCapture } from '../hooks/useCapture'
import { useGoBack } from '../hooks/useGoBack'
import { usePlaces } from '../hooks/usePlaces'
import { paths } from '../routes'
import { categoryLabel } from '../utils/actionLabels'
import { findSavedPlace } from '../utils/places'
import './CapturePage.css'

// 원본 상세 (US-04, 05, 06, 12, 13, 17). 모양은 docs/design/screens/06~11
// 주소: /captures/:captureId  (알림을 누르면 이 화면이 열린다)
// - 제목·설명: 눌러서 바로 수정
// - warnings: 노란 경고 칸
// - 공지(notice)만 [단톡방에 공유하기]. 공유 중이면 행동 카드마다 완료 현황
// - 종류별 차이: 기프티콘은 원본 이미지 크게, 장소는 행동 카드 대신 장소 정보
// - 맨 아래 삭제. 삭제하면 이전 화면으로
export default function CapturePage() {
  const { captureId } = useParams()
  const { capture, setCapture, share, loading, error, reload, replaceAction, refreshShare } =
    useCapture(captureId)
  const [viewImage, setViewImage] = useState(false)

  if (loading) {
    return (
      <main className="app capture">
        <BackButton />
        <div className="empty">불러오는 중…</div>
      </main>
    )
  }
  if (error) {
    return (
      <main className="app capture">
        <BackButton />
        <div className="empty stack">
          <span>원본을 불러오지 못했어요</span>
          <button type="button" className="chip capture-center" onClick={reload}>
            다시 시도
          </button>
        </div>
      </main>
    )
  }

  const isPlace = capture.category === 'place'

  async function saveField(field, value) {
    const updated = await updateCapture(capture.id, { [field]: value })
    setCapture((c) => ({ ...c, [field]: updated[field] ?? value }))
  }

  return (
    <main className="app capture">
      <BackButton />

      <div className="capture-head">
        <div className="capture-head-text">
          <span className="badge capture-badge">{categoryLabel(capture.category)}</span>
          <EditableText
            label="제목"
            value={capture.title}
            maxLength={200}
            className="capture-title"
            onSave={(v) => saveField('title', v)}
          />
          <HeadSub capture={capture} />
        </div>
        <button
          type="button"
          className="capture-thumb"
          aria-label={capture.imageUrl ? '원본 이미지 크게 보기' : '붙여넣은 원문 보기'}
          onClick={() => setViewImage(true)}
          disabled={!capture.imageUrl && !capture.rawText}
        >
          <Thumb capture={capture} />
        </button>
      </div>

      <EditableText
        label="설명"
        value={capture.summary}
        maxLength={2000}
        className="capture-summary"
        multiline
        onSave={(v) => saveField('summary', v)}
      />

      {capture.warnings.map((w, i) => (
        <div key={i} className="capture-warning">
          주의: {w}
        </div>
      ))}

      {capture.category === 'notice' && (
        <ShareBox captureId={capture.id} share={share} onRefresh={refreshShare} />
      )}

      {capture.category === 'gifticon' && capture.imageUrl && (
        <div className="card capture-gift">
          <img src={capture.imageUrl} alt="쿠폰 원본" />
          <button type="button" className="chip capture-wide" onClick={() => setViewImage(true)}>
            크게 보기
          </button>
        </div>
      )}

      {isPlace ? (
        <PlaceInfo capture={capture} />
      ) : (
        <TodoSection capture={capture} share={share} onChange={replaceAction} />
      )}

      <DeleteSection capture={capture} shared={Boolean(share)} />

      {viewImage &&
        (capture.imageUrl ? (
          <ImageViewer src={capture.imageUrl} onClose={() => setViewImage(false)} />
        ) : (
          <TextViewer text={capture.rawText} onClose={() => setViewImage(false)} />
        ))}
    </main>
  )
}

// 해야 할 일 목록 + 같은 동네 저장 장소 추천 (장소 원본이 아닐 때)
// 저장 장소 목록을 여기서 한 번 불러와 [저장 장소에 담기] 버튼과 추천 칸이 같이 쓴다
function TodoSection({ capture, share, onChange }) {
  const { places, loaded, reload } = usePlaces()
  const actions = capture.actions
  const allDone = actions.length > 0 && actions.every((a) => a.status === 'done')
  // 약속·참석 일정의 장소만 담는다 (추천 칸과 같은 기준, MEET_TYPES).
  // 제출·입금의 장소("깃허브 저장소", "LMS")나 기프티콘의 사용처는 가볼 곳이 아니다
  const canKeep = (a) => loaded && MEET_TYPES.includes(a.type) && Boolean(a.location)

  // 일정에 적힌 장소를 저장 장소 탭에 담는다. 동네는 이 원본의 동네를 그대로 쓴다
  async function keepPlace(action) {
    await savePlaceFromAction({
      location: action.location,
      areaTag: capture.areaTag,
      from: action.title,
    })
    await reload()
  }

  return (
    <>
      {allDone && <div className="capture-alldone">할 일을 모두 마쳤어요</div>}
      <div className="row">
        <h2 className="section-title">해야 할 일 {actions.length}개</h2>
        <Link to={paths.actionNew(capture.id)} className="capture-add">
          + 행동 추가
        </Link>
      </div>
      {actions.length === 0 && <div className="empty">해야 할 일이 없어요</div>}
      {actions.map((a) => (
        <ActionCard
          key={a.id}
          action={a}
          share={share}
          imageUrl={capture.imageUrl}
          placeKeep={
            canKeep(a)
              ? { saved: findSavedPlace(places, a.location), onSave: () => keepPlace(a) }
              : undefined
          }
          onChange={onChange}
        />
      ))}
      {/* 분석으로 만든 약속에도 같은 동네 저장 장소 추천 (#124) */}
      {shouldRecommend(capture) && (
        <NearbyPlaces capture={capture} places={loaded ? places : null} onPlacesChange={reload} />
      )}
    </>
  )
}

// 제목 아래 작은 줄: 보낸 곳 / 장소면 "성수 · 10/14 저장"
function HeadSub({ capture }) {
  if (capture.category === 'place') {
    const saved = new Date(capture.createdAt)
    return (
      <div className="muted">
        {capture.areaTag && <span className="badge">{capture.areaTag}</span>}
        {capture.areaTag && ' · '}
        {saved.getMonth() + 1}/{saved.getDate()} 저장
      </div>
    )
  }
  return capture.organizer ? <div className="muted">{capture.organizer}</div> : null
}

// 눌러서 바로 고치는 글자. Enter(한 줄일 때)나 다른 곳을 누르면 저장, Esc는 취소
// maxLength: 서버 글자 수 제한 (넘으면 422로 저장 실패)
function EditableText({ label, value, className, multiline = false, maxLength, onSave }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(value)
  const [error, setError] = useState('')

  async function finish() {
    setEditing(false)
    const next = draft.trim()
    if (!next || next === value) return setDraft(value)
    try {
      setError('')
      await onSave(next)
    } catch {
      setDraft(value)
      setError(`${label}을 저장하지 못했어요`)
    }
  }

  function onKeyDown(e) {
    if (e.key === 'Enter' && !multiline) {
      e.preventDefault()
      e.target.blur()
    }
    if (e.key === 'Escape') {
      setDraft(value)
      setEditing(false)
    }
  }

  if (editing) {
    const Field = multiline ? 'textarea' : 'input'
    return (
      <Field
        className={`input capture-edit ${className}`}
        aria-label={`${label} 수정`}
        rows={multiline ? 3 : undefined}
        value={draft}
        maxLength={maxLength}
        autoFocus
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={onKeyDown}
        onBlur={finish}
      />
    )
  }
  return (
    <>
      <button
        type="button"
        className={`capture-editable ${className}`}
        aria-label={`${label} 수정`}
        onClick={() => {
          setDraft(value)
          setEditing(true)
        }}
      >
        <span>{value || `${label} 없음`}</span>
        <PencilIcon />
      </button>
      {error && <div className="error capture-small">{error}</div>}
    </>
  )
}

function PencilIcon() {
  return (
    <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none">
      <path d="M4 20h4L19 9l-4-4L4 16v4z" stroke="var(--c-muted)" strokeWidth="2" />
    </svg>
  )
}

// 공지 공유: 공유 전이면 [단톡방에 공유하기], 공유 중이면 링크 복사·새로고침
function ShareBox({ captureId, share, onRefresh }) {
  const [notice, setNotice] = useState('')

  if (!share) {
    return (
      <Link to={paths.shareSetup(captureId)} className="btn btn-primary">
        단톡방에 공유하기
      </Link>
    )
  }

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(share.url)
      setNotice('링크를 복사했어요')
    } catch {
      setNotice('복사하지 못했어요')
    }
  }

  return (
    <div className="card capture-sharing">
      <div className="capture-sharing-title">단톡방에 공유 중</div>
      <div className="capture-sharing-buttons">
        <button type="button" className="chip capture-grow" onClick={copyLink}>
          공유 링크 복사
        </button>
        <button type="button" className="chip" onClick={onRefresh}>
          새로고침
        </button>
      </div>
      {notice && <div className="muted">{notice}</div>}
    </div>
  )
}

// 장소 원본: 행동 카드 대신 장소 정보
// [지도에서 보기]는 주소·위치가 있으면 주소로, 없으면 "동네 + 가게 이름"으로 검색한다
// (저장 장소 탭·약속 추천과 같은 규칙, #124)
function PlaceInfo({ capture }) {
  const place = capture.actions.find((a) => a.location)?.location
  const address = place && place !== capture.title ? place : null
  const query = place || [capture.areaTag, capture.title].filter(Boolean).join(' ')
  return (
    <div className="card card-lg">
      <div className="muted">장소</div>
      <div className="action-title">{capture.title}</div>
      {/* 일정에서 담은 장소는 이름과 주소가 같아서, 같으면 주소를 또 적지 않는다 */}
      {(capture.areaTag || address) && (
        <div className="capture-small">
          {[capture.areaTag, address].filter(Boolean).join(' · ')}
        </div>
      )}
      {capture.areaTag && (
        <div className="muted">{capture.areaTag}에 약속을 등록하면 이 장소를 추천해 드려요</div>
      )}
      <div>
        <a
          className="chip"
          href={`https://map.kakao.com/link/search/${encodeURIComponent(query)}`}
          target="_blank"
          rel="noreferrer"
        >
          지도에서 보기
        </a>
      </div>
    </div>
  )
}

// 맨 아래 삭제. 한 번 더 물어본 뒤 지우고 이전 화면으로
function DeleteSection({ capture, shared }) {
  const goBack = useGoBack()
  const [asking, setAsking] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')
  const what = capture.category === 'notice' ? '공지' : '캡처'
  const count = capture.actions.length

  let message = `원본과 해야 할 일 ${count}개, 예약된 알림이 모두 함께 삭제돼요.`
  if (capture.category === 'place') message = '원본이 삭제되고 저장 장소 목록에서도 빠져요.'
  if (shared) {
    message = `공유 링크가 더 이상 열리지 않고, 받은 사람들의 체크 기록과 해야 할 일 ${count}개, 알림이 모두 함께 삭제돼요.`
  }

  async function remove() {
    setDeleting(true)
    setError('')
    try {
      await deleteCapture(capture.id)
      goBack()
    } catch {
      setError('삭제하지 못했어요. 잠시 뒤 다시 해 주세요')
      setDeleting(false)
    }
  }

  if (!asking) {
    return (
      <button type="button" className="btn capture-delete" onClick={() => setAsking(true)}>
        이 {what} 삭제
      </button>
    )
  }
  return (
    <div className="card card-lg capture-confirm">
      <div className="action-title">정말 삭제할까요?</div>
      <div className="muted">{message}</div>
      {error && <div className="error capture-small">{error}</div>}
      <div className="capture-sharing-buttons">
        <button type="button" className="btn btn-ghost" onClick={() => setAsking(false)}>
          취소
        </button>
        <button
          type="button"
          className="btn capture-delete-confirm"
          disabled={deleting}
          onClick={remove}
        >
          삭제
        </button>
      </div>
    </div>
  )
}

// 원본 썸네일: 이미지 > 붙여넣은 원문 앞부분 > 직접 등록 > 원본 없음
function Thumb({ capture }) {
  if (capture.imageUrl) return <img src={capture.imageUrl} alt="" />
  if (capture.rawText) return <span className="capture-thumb-text">{capture.rawText}</span>
  if (capture.inputType === 'manual') return '직접 등록'
  return '원본 없음'
}

// 붙여넣은 원문 화면 가득 보기. 글을 고르거나 스크롤할 수 있게 글 상자를 눌러도 닫히지 않음
function TextViewer({ text, onClose }) {
  return (
    <div className="capture-viewer" role="dialog" aria-label="붙여넣은 원문" onClick={onClose}>
      <div className="capture-viewer-text" onClick={(e) => e.stopPropagation()}>
        {text}
      </div>
      <button type="button" className="chip capture-viewer-close" onClick={onClose}>
        닫기
      </button>
    </div>
  )
}

// 원본 이미지 화면 가득 보기. 아무 데나 누르면 닫힘
function ImageViewer({ src, onClose }) {
  return (
    <div className="capture-viewer" role="dialog" aria-label="원본 이미지" onClick={onClose}>
      <img src={src} alt="원본 이미지" />
      <button type="button" className="chip capture-viewer-close" onClick={onClose}>
        닫기
      </button>
    </div>
  )
}
