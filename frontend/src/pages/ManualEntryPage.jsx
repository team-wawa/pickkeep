import { useState } from 'react'
import { useLocation, useSearchParams } from 'react-router-dom'
import BackButton from '../components/BackButton'
import { AppointmentFields, AppointmentRecommend } from '../components/AppointmentFields'
import AreaField from '../components/AreaField'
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
// 저장 후: + 탭 목록의 그 사진을 실패에서 완료로 바꾸고 이전 화면으로 돌아간다
//
// 종류마다 입력 칸이 다르다. 약속 말고는 원본 1개 + 행동 여러 개 (근거 문장 빈칸, 신뢰도 high, POST /captures/manual)
// - 공지: 제목, 보낸 곳(선택), 설명(선택), 해야 할 일 여러 개 (날짜 필수)
// - 약속 (이미지 없이 들어온 경우만): 제목(선택), 날짜, 시간, 동네(선택). 제목이나 동네 중 하나는 있어야 저장
//     제목을 비우면 "성수에서 약속"처럼 동네로 만든다. 약속 1건 (POST /appointments)
//     저장 후: 동네를 적었으면 같은 동네의 저장 장소 추천 → [확인]을 누르면 이전 화면. 동네가 없으면 바로 이전 화면
//     실패한 캡처를 적을 때는 사진을 약속에 붙일 수 없어서, 원본 종류 "대화·약속"으로만 고른다 (칸은 기타와 같음)
// - 기프티콘: 상품명, 사용처(선택), 유효기간, 쿠폰 번호(선택) → "유효기간 만료" 행동 1개 (쿠폰 보관함에 나옴)
// - 티켓: 공연·경기 이름, 예매 오픈 일시(선택), 관람 일시(선택), 장소(선택), 예매 링크(선택), 좌석·메모(선택)
//     → 오픈 일시가 있으면 "오픈 시각" 행동, 관람 일시가 있으면 "참석 일정" 행동. 둘 중 하나는 있어야 저장
//     오픈은 날짜와 시각을 같이 적어야 저장 (오픈 10분 전 알림이라, 시각이 없으면 종일 일정이 돼 아침에 알림이 감)
// - 장소: 가게 이름, 동네(선택), 주소·위치(선택), 메모(선택) → 날짜 없는 "가보기" 행동 1개 (저장 장소 탭에 동네별로)
// - 기타: 제목, 메모(선택), 할 일(선택, 날짜 없어도 됨)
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
// 공지에 나올 만한 것만 (오픈 시각·약속·유효기간은 티켓·약속·기프티콘 종류로)
const NOTICE_TYPES = ACTION_TYPES.filter((a) =>
  ['submission', 'payment', 'refund', 'event', 'other'].includes(a.value),
)

// 종류마다 다른 칸 묶음 (form). 공지·기타는 "해야 할 일" 여러 개
const FORMS = {
  notice: {
    titleLabel: '제목',
    placeholder: '예: 겨울 캠프 참가자 모집',
    hint: '마감이 여러 개면 할 일을 나눠 적어 주세요. 날짜마다 따로 알려 드려요',
    submit: '저장하기',
    descLabel: '설명 (선택)',
    todoTypes: NOTICE_TYPES,
    defaultType: 'submission',
    todoPlaceholder: '예: 참가 신청서 내기',
    dateRequired: true,
  },
  appointment: {
    titleLabel: '제목 (선택)',
    placeholder: "예: 민지와 저녁 · 비우면 '성수에서 약속'",
    hint: '날짜·시간·동네를 적으면 같은 동네에 저장해 둔 장소를 바로 추천해 드려요',
    submit: '약속 저장하기',
  },
  gifticon: {
    titleLabel: '상품명',
    placeholder: '예: 아메리카노 T',
    hint: '유효기간을 적으면 쿠폰 보관함에 모아 두고 만료 전에 알려 드려요',
    submit: '저장하기',
  },
  ticket: {
    titleLabel: '공연·경기 이름',
    placeholder: '예: 아이유 콘서트',
    hint: '예매 오픈 일시와 관람 일시를 적으면 각각 미리 알려 드려요',
    submit: '저장하기',
  },
  place: {
    titleLabel: '가게 이름',
    placeholder: '예: 성수 소금빵집',
    hint: '동네를 적으면 저장 장소 탭에서 동네별로 모이고, 그 동네에 약속을 잡으면 추천해 드려요',
    submit: '저장하기',
  },
  other: {
    titleLabel: '제목',
    placeholder: '예: 병원 예약 메모',
    hint: '날짜가 없어도 돼요. 날짜를 적은 할 일만 알려 드려요',
    submit: '저장하기',
    descLabel: '메모 (선택)',
    todoTypes: ACTION_TYPES,
    defaultType: 'other',
    todoPlaceholder: '예: 진료 예약 확인하기',
    dateRequired: false,
  },
}

function formOf(category, canAppointment) {
  if (category === APPOINTMENT) return canAppointment ? 'appointment' : 'other'
  return FORMS[category] ? category : 'other'
}

// actionType 이 빈칸이면 종류의 기본값을 쓴다 (종류를 바꿔도 고른 적 없는 칸은 따라 바뀌게)
let nextId = 1
const newTodo = (date = '') => ({
  id: nextId++,
  title: '',
  actionType: '',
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

// "아메리카노 T 사용하기". 서버의 행동 제목 상한(200자)을 넘지 않게 앞을 자른다
function withVerb(title, verb) {
  return `${title.slice(0, 200 - verb.length - 1)} ${verb}`
}

// 예매 링크: 주소 앞에 http(s)가 없으면 https:// 를 붙인다 (상세 화면은 http(s) 주소만 버튼으로 보여 줌)
function toLink(value) {
  const v = value.trim()
  if (!v) return ''
  return /^https?:\/\//i.test(v) ? v : `https://${v}`
}

// 서버가 받는 할 일 개수 상한 (PRD 12.5 POST /captures/manual)
const MAX_TODOS = 20
// 주소로 이동할 때마다 화면을 새로 만든다 (key). (#165)
// 이 화면에서 같은 화면의 다른 주소로 갈 때(약속 저장 뒤 [직접 적어 저장] → 장소 등록),
// 주소만 바뀌고 입력 칸과 "약속을 저장했어요" 화면이 그대로 남는 것을 막는다
export default function ManualEntryPage() {
  const { key } = useLocation()
  return <ManualEntryForm key={key} />
}

function ManualEntryForm() {
  const { state } = useLocation()
  // 캘린더 [이 날 할 일 추가]: 주소의 ?date=YYYY-MM-DD 로 첫 할 일의 날짜를 채운다
  const [searchParams] = useSearchParams()
  const goBack = useGoBack(paths.add)
  const { markManualSaved } = useUploads()
  // 실패한 캡처를 적는 중이면 약속 칸으로 바꾸지 않는다 (사진을 약속에 붙일 수 없음)
  const canAppointment = !state?.imageUrl
  const dateParam = validDate(searchParams.get('date'))
  // 추천 칸의 [직접 적어 저장]: 주소의 ?type=place&area=성수 로 종류 "장소"와 동네 칸을 채운다
  const typeParam = searchParams.get('type')
  const [category, setCategory] = useState(() => {
    if (typeParam === 'place') return 'place'
    return canAppointment && typeParam === 'appointment' ? APPOINTMENT : 'notice'
  })
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [organizer, setOrganizer] = useState('')
  const [todos, setTodos] = useState(() => [newTodo(dateParam)])
  const [appt, setAppt] = useState(() => ({ date: dateParam || todayText(), time: '', area: '' }))
  const [gift, setGift] = useState(() => ({ expiry: dateParam, store: '', code: '' }))
  const [ticket, setTicket] = useState(() => ({
    openDate: '',
    openTime: '',
    showDate: dateParam,
    showTime: '',
    venue: '',
    link: '',
  }))
  const [place, setPlace] = useState(() => ({
    area: (searchParams.get('area') || '').slice(0, 50),
    location: '',
  }))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [savedArea, setSavedArea] = useState(null) // 약속 저장이 끝난 동네 이름

  const form = formOf(category, canAppointment)
  const cfg = FORMS[form]
  const hasTodos = Boolean(cfg.todoTypes)
  const trimmedTitle = title.trim()
  const trimmedArea = appt.area.trim()

  // 할 일 칸이 비어 있으면 건너뛴다. 공지는 제목을 적었는데 날짜가 없으면 저장할 수 없다
  const filled = todos.filter((t) => t.title.trim())
  const missingDate = Boolean(cfg.dateRequired) && filled.some((t) => !t.date)

  // 저장을 막는 이유. 빈 문자열이면 저장할 수 있다 (할 일 날짜 빠짐은 카드마다 따로 알려 준다)
  let missing = ''
  if (form === 'appointment') {
    if (!trimmedTitle && !trimmedArea) missing = '제목이나 동네 중 하나는 적어야 저장할 수 있어요'
  } else if (!trimmedTitle) {
    missing = `${cfg.titleLabel}을 적어야 저장할 수 있어요`
  } else if (form === 'gifticon' && !gift.expiry) {
    missing = '유효기간을 적어야 저장할 수 있어요'
  } else if (form === 'ticket' && !ticket.openDate && !ticket.showDate) {
    missing = '예매 오픈 일시나 관람 일시 중 하나는 적어야 저장할 수 있어요'
  } else if (form === 'ticket' && ticket.openDate && !ticket.openTime) {
    missing = '예매 오픈 시각도 적어 주세요. 오픈 10분 전에 알려 드려요'
  } else if (form === 'ticket' && !ticket.openDate && ticket.openTime) {
    missing = '예매 오픈 날짜도 적어 주세요'
  }
  const canSave =
    !saving && !missing && !(form === 'appointment' && !appt.date) && !(hasTodos && missingDate)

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

  // 원본에 붙일 행동들. 기프티콘·티켓·장소는 칸에서 행동을 만든다 (AI 분석 결과와 같은 모양)
  function actionsToSave() {
    if (form === 'gifticon') {
      const code = gift.code.trim()
      return [
        {
          title: withVerb(trimmedTitle, '사용하기'),
          actionType: 'expiry',
          date: gift.expiry,
          time: '',
          allDay: true,
          location: gift.store.trim(),
          quickActions: code ? [{ type: 'copy', label: '쿠폰 번호 복사', value: code }] : [],
        },
      ]
    }
    if (form === 'ticket') {
      const link = toLink(ticket.link)
      const linkButton = link ? [{ type: 'link', label: '예매 페이지 열기', value: link }] : []
      const actions = []
      if (ticket.openDate) {
        actions.push({
          title: withVerb(trimmedTitle, '예매하기'),
          actionType: 'ticketing',
          date: ticket.openDate,
          time: ticket.openTime,
          allDay: false,
          quickActions: linkButton,
        })
      }
      if (ticket.showDate) {
        actions.push({
          title: withVerb(trimmedTitle, '관람하기'),
          actionType: 'event',
          date: ticket.showDate,
          time: ticket.showTime,
          allDay: false,
          location: ticket.venue.trim(),
          // 예매 링크는 예매하기에 붙인다. 오픈 일시가 없으면 관람하기에
          quickActions: ticket.openDate ? [] : linkButton,
        })
      }
      return actions
    }
    if (form === 'place') {
      return [
        {
          title: withVerb(trimmedTitle, '가보기'),
          actionType: 'visit',
          date: '',
          time: '',
          allDay: false,
          location: place.location.trim(),
        },
      ]
    }
    return filled.map((t) => ({
      ...t,
      title: t.title.trim(),
      actionType: t.actionType || cfg.defaultType,
    }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (!canSave) return
    setSaving(true)
    setError('')
    try {
      if (form === 'appointment') {
        await saveAppointment()
        return
      }
      const actions = actionsToSave()
      const saved = await saveManualCapture({
        imagePath: state?.imagePath,
        category,
        title: trimmedTitle,
        description: form === 'gifticon' ? '' : description.trim(),
        organizer: form === 'notice' ? organizer.trim() || null : null,
        areaTag: form === 'place' ? place.area.trim() || null : null,
        todos: actions,
      })
      if (state?.uploadId !== undefined) {
        markManualSaved(state.uploadId, {
          title: trimmedTitle,
          actionCount: actions.length,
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
        {cfg.hint && <p className="muted manual-hint">{cfg.hint}</p>}
      </div>

      <label className="field">
        <span className="manual-label">{cfg.titleLabel}</span>
        <input
          className="input"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder={cfg.placeholder}
          maxLength={200}
          required={form !== 'appointment'}
        />
      </label>

      {form === 'notice' && (
        <label className="field">
          <span className="manual-label">보낸 곳 (선택)</span>
          <input
            className="input"
            value={organizer}
            onChange={(e) => setOrganizer(e.target.value)}
            placeholder="예: 컴퓨터공학과 학생회"
            maxLength={100}
          />
        </label>
      )}

      {form === 'appointment' && (
        <AppointmentFields
          date={appt.date}
          time={appt.time}
          area={appt.area}
          onChange={(patch) => setAppt((a) => ({ ...a, ...patch }))}
        />
      )}

      {form === 'gifticon' && (
        <GifticonFields value={gift} onChange={(patch) => setGift((g) => ({ ...g, ...patch }))} />
      )}

      {form === 'ticket' && (
        <>
          <TicketFields
            value={ticket}
            onChange={(patch) => setTicket((t) => ({ ...t, ...patch }))}
          />
          <DescriptionField
            label="좌석·메모 (선택)"
            placeholder="예: 2층 B구역 12열"
            value={description}
            onChange={setDescription}
          />
        </>
      )}

      {form === 'place' && (
        <>
          <AreaField value={place.area} onChange={(area) => setPlace((p) => ({ ...p, area }))} />
          <label className="field">
            <span className="manual-label">주소·위치 (선택)</span>
            <input
              className="input"
              value={place.location}
              onChange={(e) => setPlace((p) => ({ ...p, location: e.target.value }))}
              placeholder="예: 성수동1가 12-3 · 적으면 지도를 주소로 찾아요"
              maxLength={300}
            />
          </label>
          <DescriptionField
            label="메모 (선택)"
            placeholder="예: 소금빵이 유명해요"
            value={description}
            onChange={setDescription}
          />
        </>
      )}

      {hasTodos && (
        <>
          <DescriptionField label={cfg.descLabel} value={description} onChange={setDescription} />

          <h2 className="section-title">{cfg.dateRequired ? '해야 할 일' : '해야 할 일 (선택)'}</h2>
          {todos.map((t) => (
            <TodoCard
              key={t.id}
              todo={t}
              types={cfg.todoTypes}
              defaultType={cfg.defaultType}
              placeholder={cfg.todoPlaceholder}
              showWarn={cfg.dateRequired && Boolean(t.title.trim()) && !t.date}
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

      {missing && <p className="muted">{missing}</p>}
      {error && <p className="manual-error">{error}</p>}

      <button type="submit" className="btn btn-primary manual-submit" disabled={!canSave}>
        {saving ? '저장하는 중…' : error ? '다시 시도' : cfg.submit}
      </button>
    </form>
  )
}

function DescriptionField({ label, placeholder, value, onChange }) {
  return (
    <label className="field">
      <span className="manual-label">{label}</span>
      <textarea
        className="input manual-textarea"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        rows={3}
        maxLength={2000}
      />
    </label>
  )
}

// 기프티콘 칸: 사용처, 유효기간(필수), 쿠폰 번호
// 저장하면 "유효기간 만료" 행동 1개가 생겨 쿠폰 보관함에 나온다. 사용처는 보관함 카드에, 쿠폰 번호는 [쿠폰 번호 복사] 버튼으로
function GifticonFields({ value, onChange }) {
  return (
    <>
      <label className="field">
        <span className="manual-label">사용처 (선택)</span>
        <input
          className="input"
          value={value.store}
          onChange={(e) => onChange({ store: e.target.value })}
          placeholder="예: 스타벅스"
          maxLength={300}
        />
      </label>
      <label className="field">
        <span className="manual-label">유효기간</span>
        <input
          className="input"
          type="date"
          value={value.expiry}
          onChange={(e) => onChange({ expiry: e.target.value })}
          required
        />
      </label>
      <label className="field">
        <span className="manual-label">쿠폰 번호 (선택)</span>
        <input
          className="input"
          value={value.code}
          onChange={(e) => onChange({ code: e.target.value })}
          placeholder="예: 1234 5678 9012"
          maxLength={300}
        />
      </label>
    </>
  )
}

// 티켓 칸: 예매 오픈 일시, 관람 일시, 장소, 예매 링크 (모두 선택. 일시는 둘 중 하나는 있어야 저장, 오픈은 날짜·시각 둘 다)
function TicketFields({ value, onChange }) {
  return (
    <>
      <DateTimeRow
        label="예매 오픈 (선택)"
        date={value.openDate}
        time={value.openTime}
        onChange={({ date, time }) =>
          onChange({
            ...(date !== undefined && { openDate: date }),
            ...(time !== undefined && { openTime: time }),
          })
        }
      />
      <DateTimeRow
        label="관람 일시"
        date={value.showDate}
        time={value.showTime}
        onChange={({ date, time }) =>
          onChange({
            ...(date !== undefined && { showDate: date }),
            ...(time !== undefined && { showTime: time }),
          })
        }
      />
      <label className="field">
        <span className="manual-label">장소 (선택)</span>
        <input
          className="input"
          value={value.venue}
          onChange={(e) => onChange({ venue: e.target.value })}
          placeholder="예: 잠실 올림픽주경기장"
          maxLength={300}
        />
      </label>
      <label className="field">
        <span className="manual-label">예매 링크 (선택)</span>
        <input
          className="input"
          inputMode="url"
          value={value.link}
          onChange={(e) => onChange({ link: e.target.value })}
          placeholder="예: https://tickets.example.com/..."
          maxLength={300}
        />
      </label>
    </>
  )
}

// 날짜 + 시각 한 줄. 시각을 비우면 종일
function DateTimeRow({ label, date, time, onChange }) {
  return (
    <div className="stack">
      <span className="manual-label">{label}</span>
      <div className="manual-row">
        <input
          className="input"
          type="date"
          aria-label={`${label} 날짜`}
          value={date}
          onChange={(e) => onChange({ date: e.target.value })}
        />
        <input
          className="input"
          type="time"
          aria-label={`${label} 시각`}
          value={time}
          onChange={(e) => onChange({ time: e.target.value })}
        />
      </div>
    </div>
  )
}

// 해야 할 일 1개
function TodoCard({
  todo,
  types,
  defaultType,
  placeholder,
  showWarn,
  removable,
  onChange,
  onRemove,
}) {
  const type = todo.actionType || defaultType
  // 다른 종류에서 고른 값이 이 종류 목록에 없으면 그 값도 같이 보여 준다
  const options = types.some((a) => a.value === type)
    ? types
    : [...types, ...ACTION_TYPES.filter((a) => a.value === type)]

  return (
    <div className="card manual-todo">
      <label className="field">
        <span className="manual-label">할 일</span>
        <input
          className="input"
          value={todo.title}
          onChange={(e) => onChange({ title: e.target.value })}
          placeholder={placeholder}
          maxLength={200}
        />
      </label>

      <label className="field">
        <span className="manual-label">종류</span>
        <select
          className="input"
          value={type}
          onChange={(e) => onChange({ actionType: e.target.value })}
        >
          {options.map((a) => (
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
