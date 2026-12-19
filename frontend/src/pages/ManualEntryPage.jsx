import { useState } from 'react'
import { useLocation, useSearchParams } from 'react-router-dom'
import BackButton from '../components/BackButton'
import { AppointmentFields, AppointmentRecommend } from '../components/AppointmentFields'
import { useGoBack } from '../hooks/useGoBack'
import { useUploads } from '../hooks/uploadsContext'
import { saveManualCapture } from '../api/manual'
import { createAppointment } from '../api/appointments'
import { paths } from '../routes'
import './ManualEntryPage.css'

// 직접 등록 (+ 탭) · 직접 입력 (분석에 실패한 캡처). 모양은 docs/design/screens/16-manual-entry.png
// PRD 11장 "분석에 실패했어요 + 직접 입력 화면", US-10 약속 등록
// 주소: /add/manual
//   ?date=YYYY-MM-DD 로 날짜를 채울 수 있다 (캘린더 [이 날 할 일 추가]·[이 날 약속 추가])
//   ?type=appointment 면 종류를 "약속"으로 고른 채 연다 (캘린더 [이 날 약속 추가])
// 보여주는 데이터: 실패한 캡처의 원본 이미지. 이전 화면이 navigate의 state로 넘겨 준다.
//   이미지가 없으면(+ 탭에서 바로 들어온 경우) 이미지 칸을 숨기고 입력 칸만 보여준다
//   ({ imageUrl: 화면에 보여줄 주소, imagePath: 서버에 저장된 경로, uploadId: + 탭 목록의 사진 번호 })
// 입력: 종류(공지·약속·기프티콘·티켓·장소·기타), 제목, 설명(선택), 해야 할 일 여러 개
// 만드는 데이터: 원본 1개 + 행동 여러 개 (근거 문장 빈칸, 신뢰도 high)
// 저장 후: + 탭 목록의 그 사진을 실패에서 완료로 바꾸고 이전 화면으로 돌아간다
//
// 종류 "약속" (이미지 없이 들어온 경우만): 해야 할 일 칸 대신 날짜·시간·동네 칸이 나온다
//   제목(선택)이나 동네 중 하나는 있어야 저장. 제목을 비우면 "성수에서 약속"처럼 동네로 만든다
//   만드는 데이터: 약속 1건 (POST /appointments)
//   저장 후: 동네를 적었으면 같은 동네의 저장 장소 추천 → [확인]을 누르면 이전 화면. 동네가 없으면 바로 이전 화면
//   실패한 캡처를 적을 때는 사진을 약속에 붙일 수 없어서, 원본 종류 "대화·약속"으로만 고른다
const APPOINTMENT = 'chat'
const CATEGORIES = [
  { value: 'notice', label: '공지' },
  { value: APPOINTMENT, label: '약속' },
  { value: 'gifticon', label: '기프티콘' },
  { value: 'ticket', label: '티켓' },
  { value: 'place', label: '장소' },
  { value: 'other', label: '기타' },
]

// docs/ai-output-format.md 의 action_type
const ACTION_TYPES = [
  { value: 'submission', label: '제출·신청 마감' },
  { value: 'payment', label: '입금·결제 기한' },
  { value: 'refund', label: '환불·취소 마감' },
  { value: 'ticketing', label: '오픈 시각' },
  { value: 'event', label: '참석 일정' },
  { value: 'appointment', label: '약속' },
  { value: 'expiry', label: '유효기간 만료' },
  { value: 'other', label: '기타' },
]

let nextId = 1
const newTodo = (date = '') => ({
  id: nextId++,
  title: '',
  actionType: 'submission',
  date,
  time: '',
  allDay: false,
})

// 주소로 받은 날짜가 실제 있는 날짜면 그대로, 아니면 빈칸 (2026-02-30 같은 값은 버린다)
function validDate(param) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(param ?? '')) return ''
  const [y, m, d] = param.split('-').map(Number)
  const date = new Date(y, m - 1, d)
  const ok = date.getFullYear() === y && date.getMonth() === m - 1 && date.getDate() === d
  return ok ? param : ''
}

function todayText() {
  const d = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

// 서버가 받는 할 일 개수 상한 (PRD 12.5 POST /captures/manual)
const MAX_TODOS = 20
export default function ManualEntryPage() {
  const { state } = useLocation()
  // 캘린더 [이 날 할 일 추가]: 주소의 ?date=YYYY-MM-DD 로 첫 할 일의 날짜를 채운다
  const [searchParams] = useSearchParams()
  const goBack = useGoBack(paths.add)
  const { markManualSaved } = useUploads()
  // 실패한 캡처를 적는 중이면 약속 칸으로 바꾸지 않는다 (사진을 약속에 붙일 수 없음)
  const canAppointment = !state?.imageUrl
  const dateParam = validDate(searchParams.get('date'))
  const [category, setCategory] = useState(() =>
    canAppointment && searchParams.get('type') === 'appointment' ? APPOINTMENT : 'notice',
  )
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [todos, setTodos] = useState(() => [newTodo(dateParam)])
  const [appt, setAppt] = useState(() => ({ date: dateParam || todayText(), time: '', area: '' }))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [savedArea, setSavedArea] = useState(null) // 약속 저장이 끝난 동네 이름

  const isAppointment = canAppointment && category === APPOINTMENT
  const trimmedTitle = title.trim()
  const trimmedArea = appt.area.trim()

  // 할 일 칸이 비어 있으면 건너뛴다. 제목을 적었는데 날짜가 없으면 저장할 수 없다
  const filled = todos.filter((t) => t.title.trim())
  const missingDate = filled.some((t) => !t.date)
  const canSave =
    !saving &&
    (isAppointment
      ? Boolean(appt.date) && Boolean(trimmedTitle || trimmedArea)
      : Boolean(trimmedTitle) && !missingDate)

  function updateTodo(id, patch) {
    setTodos((list) => list.map((t) => (t.id === id ? { ...t, ...patch } : t)))
  }

  async function saveAppointment() {
    await createAppointment({
      title: trimmedTitle || `${trimmedArea}에서 약속`,
      date: appt.date,
      time: appt.time,
      areaTag: trimmedArea || null,
    })
    if (trimmedArea) setSavedArea(trimmedArea)
    else goBack()
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (!canSave) return
    setSaving(true)
    setError('')
    try {
      if (isAppointment) {
        await saveAppointment()
        return
      }
      const saved = await saveManualCapture({
        imagePath: state?.imagePath,
        category,
        title: title.trim(),
        description: description.trim(),
        todos: filled.map((t) => ({ ...t, title: t.title.trim() })),
      })
      if (state?.uploadId !== undefined) {
        markManualSaved(state.uploadId, {
          title: title.trim(),
          actionCount: filled.length,
          captureId: saved?.capture_id,
        })
      }
      goBack()
    } catch {
      setError('저장하지 못했어요')
    } finally {
      setSaving(false)
    }
  }

  if (savedArea) return <AppointmentRecommend area={savedArea} />

  return (
    <form className="app manual-page stack" onSubmit={handleSubmit}>
      <BackButton fallback={paths.add} />
      <h1 className="page-title">{canAppointment ? '직접 등록하기' : '직접 입력하기'}</h1>

      {state?.imageUrl && (
        <div className="manual-image">
          <img src={state.imageUrl} alt="분석에 실패한 캡처 원본" />
        </div>
      )}

      <div className="stack">
        <span className="manual-label">종류</span>
        <div className="manual-chips">
          {CATEGORIES.map((c) => (
            <button
              key={c.value}
              type="button"
              className={`chip${category === c.value ? ' is-on' : ''}`}
              aria-pressed={category === c.value}
              onClick={() => setCategory(c.value)}
            >
              {c.value === APPOINTMENT && !canAppointment ? '대화·약속' : c.label}
            </button>
          ))}
        </div>
        {isAppointment && (
          <p className="muted manual-hint">
            날짜·시간·동네를 적으면 같은 동네에 저장해 둔 장소를 바로 추천해 드려요
          </p>
        )}
      </div>

      <label className="field">
        <span className="manual-label">{isAppointment ? '제목 (선택)' : '제목'}</span>
        <input
          className="input"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder={
            isAppointment ? "예: 민지와 저녁 · 비우면 '성수에서 약속'" : '예: 학생회비 납부 안내'
          }
          maxLength={200}
          required={!isAppointment}
        />
      </label>

      {isAppointment ? (
        <AppointmentFields
          date={appt.date}
          time={appt.time}
          area={appt.area}
          onChange={(patch) => setAppt((a) => ({ ...a, ...patch }))}
        />
      ) : (
        <>
          <label className="field">
            <span className="manual-label">설명 (선택)</span>
            <textarea
              className="input manual-textarea"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              maxLength={2000}
            />
          </label>

          <h2 className="section-title">해야 할 일</h2>
          {todos.map((t) => (
            <TodoCard
              key={t.id}
              todo={t}
              showWarn={Boolean(t.title.trim()) && !t.date}
              removable={todos.length > 1}
              onChange={(patch) => updateTodo(t.id, patch)}
              onRemove={() => setTodos((list) => list.filter((x) => x.id !== t.id))}
            />
          ))}

          {todos.length < MAX_TODOS ? (
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => setTodos((l) => [...l, newTodo()])}
            >
              + 할 일 추가
            </button>
          ) : (
            <p className="muted">할 일은 {MAX_TODOS}개까지 적을 수 있어요</p>
          )}
        </>
      )}

      {isAppointment
        ? !trimmedTitle &&
          !trimmedArea && <p className="muted">제목이나 동네 중 하나는 적어야 저장할 수 있어요</p>
        : !trimmedTitle && <p className="muted">제목을 적어야 저장할 수 있어요</p>}
      {error && <p className="manual-error">{error}</p>}

      <button type="submit" className="btn btn-primary manual-submit" disabled={!canSave}>
        {saving
          ? '저장하는 중…'
          : error
            ? '다시 시도'
            : isAppointment
              ? '약속 저장하기'
              : '저장하기'}
      </button>
    </form>
  )
}

// 해야 할 일 1개
function TodoCard({ todo, showWarn, removable, onChange, onRemove }) {
  return (
    <div className="card manual-todo">
      <label className="field">
        <span className="manual-label">할 일</span>
        <input
          className="input"
          value={todo.title}
          onChange={(e) => onChange({ title: e.target.value })}
          placeholder="예: 서류 제출"
          maxLength={200}
        />
      </label>

      <label className="field">
        <span className="manual-label">종류</span>
        <select
          className="input"
          value={todo.actionType}
          onChange={(e) => onChange({ actionType: e.target.value })}
        >
          {ACTION_TYPES.map((a) => (
            <option key={a.value} value={a.value}>
              {a.label}
            </option>
          ))}
        </select>
      </label>

      <div className="manual-row">
        <label className="field">
          <span className="manual-label">날짜</span>
          <input
            className="input"
            type="date"
            value={todo.date}
            onChange={(e) => onChange({ date: e.target.value })}
          />
        </label>
        <label className="field">
          <span className="manual-label">시각</span>
          <input
            className="input"
            type="time"
            value={todo.time}
            disabled={todo.allDay}
            onChange={(e) => onChange({ time: e.target.value })}
          />
        </label>
      </div>

      <label className="manual-check">
        <input
          type="checkbox"
          checked={todo.allDay}
          onChange={(e) => onChange({ allDay: e.target.checked })}
        />
        종일
      </label>

      {showWarn && <p className="manual-error">날짜를 적어 주세요</p>}
      {removable && (
        <button type="button" className="chip manual-remove" onClick={onRemove}>
          삭제
        </button>
      )}
    </div>
  )
}
