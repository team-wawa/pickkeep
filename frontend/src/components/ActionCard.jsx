import { useState } from 'react'
import { Link } from 'react-router-dom'
import { updateAction } from '../api/actions'
import { paths } from '../routes'
import { DEADLINE_TYPES, actionTypeLabel } from '../utils/actionLabels'
import { dDay, formatDay, formatNotify, formatTime } from '../utils/date'
import './ActionCard.css'

// 원본 상세의 행동 카드 (US-04, 05, 12, 13, 17). 모양은 docs/design/screens/06~10
// - 확인이 필요한 행동(confidence low·medium, 사용자가 아직 확인 안 함)은 노란 카드 + [확인했어요]
// - share가 있으면(공유 중) 행동별 완료한 사람과 참여 가능 인원
// onChange(바뀐 행동): 서버에 저장한 뒤 화면 목록을 바꾸라고 알려 준다
// imageUrl: 원본 이미지 (계좌번호 대조 화면에 넘겨줌)
// showCapacity: 공유 전 공지에서 참여 가능 인원을 미리 넣는 칸을 보여 줄지
export default function ActionCard({ action, share, imageUrl, showCapacity, onChange }) {
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  const done = action.status === 'done'
  const needsCheck = isUncertain(action) && !done

  async function save(changes) {
    setSaving(true)
    setMessage('')
    try {
      onChange(await updateAction(action.id, changes))
    } catch {
      setMessage('저장하지 못했어요. 잠시 뒤 다시 해 주세요')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className={`card card-lg${done ? ' is-done' : needsCheck ? ' is-warn' : ''}`}>
      <div className="row">
        <span className={`badge${action.type === 'expiry' && !done ? ' is-danger' : ''}`}>
          {actionTypeLabel(action.type)}
        </span>
        <span className="muted">{whenText(action)}</span>
      </div>
      <div className="action-title">{action.title}</div>

      {needsCheck && (
        <div className="action-check">
          <span>확인이 필요해요 · 날짜를 원본과 비교해 주세요</span>
          <button type="button" disabled={saving} onClick={() => save({ editedByUser: true })}>
            확인했어요
          </button>
        </div>
      )}

      {action.notifyAt && (
        <div className="muted">
          {formatNotify(action.notifyAt, action.datetime)}
          {action.leadTimeReason && ` · ${action.leadTimeReason}`}
        </div>
      )}
      {action.requirements.length > 0 && (
        <div className="action-line">준비: {action.requirements.join(', ')}</div>
      )}
      {action.location && <div className="action-line">장소: {action.location}</div>}
      {action.evidence && <div className="evidence-box">“{action.evidence}”</div>}

      <QuickActions action={action} imageUrl={imageUrl} />

      {showCapacity && CAPACITY_TYPES.includes(action.type) && (
        <CapacityRow action={action} saving={saving} onSave={(capacity) => save({ capacity })} />
      )}

      {share && (
        <ShareProgress
          action={action}
          share={share}
          saving={saving}
          onCapacity={(capacity) => save({ capacity })}
        />
      )}

      {message && <div className="error action-message">{message}</div>}

      <div className="card-foot">
        <label className="action-done">
          <input
            type="checkbox"
            checked={done}
            disabled={saving}
            onChange={(e) => save({ status: e.target.checked ? 'done' : 'todo' })}
          />
          {action.type === 'expiry' ? '사용 완료' : '완료'}
        </label>
        <Link to={paths.actionEdit(action.id)} state={{ action }} className="action-edit">
          수정
        </Link>
      </div>
    </div>
  )
}

// 확인이 필요한 행동: AI 신뢰도가 낮고 사용자가 아직 확인·수정하지 않음
function isUncertain(action) {
  return (action.confidence === 'low' || action.confidence === 'medium') && !action.editedByUser
}

// "12/5(토) 18:00", "12/7(월) 23:59까지", "12/8(화)까지 · D-6"
function whenText(action) {
  if (!action.datetime) return ''
  const time = action.allDay ? '' : ` ${formatTime(action.datetime)}`
  const until = DEADLINE_TYPES.includes(action.type) ? '까지' : ''
  let text = `${formatDay(action.datetime)}${time}${until}`
  if (action.type === 'expiry') {
    const left = dDay(action.datetime)
    if (left >= 0) text += ` · ${left === 0 ? 'D-day' : `D-${left}`}`
  }
  return text
}

// 실행 버튼: AI가 뽑은 quick_actions + (장소가 있으면) 지도에서 보기
// 캘린더에 추가는 P1이라 아직 넣지 않음
function QuickActions({ action, imageUrl }) {
  const [notice, setNotice] = useState('')

  async function copy(text) {
    try {
      await navigator.clipboard.writeText(text)
      setNotice('복사했어요')
    } catch {
      setNotice('복사하지 못했어요')
    }
  }

  return (
    <>
      <div className="action-buttons">
        {action.quickActions.map((q, i) => (
          <QuickButton key={i} quick={q} action={action} imageUrl={imageUrl} onCopy={copy} />
        ))}
        {action.location && (
          <a
            className="chip"
            href={`https://map.kakao.com/link/search/${encodeURIComponent(action.location)}`}
            target="_blank"
            rel="noreferrer"
          >
            지도에서 보기
          </a>
        )}
      </div>
      {notice && <div className="muted">{notice}</div>}
    </>
  )
}

function QuickButton({ quick, action, imageUrl, onCopy }) {
  if (quick.type === 'link') {
    // http(s) 주소만 버튼으로 (javascript: 같은 주소는 열지 않는다)
    if (!/^https?:\/\//i.test(quick.value)) return null
    return (
      <a className="chip" href={quick.value} target="_blank" rel="noreferrer">
        {quick.label}
      </a>
    )
  }
  if (quick.type === 'call') {
    return (
      <a className="chip" href={`tel:${quick.value}`}>
        {quick.label}
      </a>
    )
  }
  // 계좌번호는 바로 복사하지 않고 원본과 대조하는 화면으로 (US-13)
  if (quick.label.includes('계좌')) {
    return (
      <Link
        className="chip"
        to={paths.accountCompare(action.id)}
        state={{ value: quick.value, evidence: action.evidence, imageUrl }}
      >
        {quick.label}
      </Link>
    )
  }
  return (
    <button type="button" className="chip" onClick={() => onCopy(quick.value)}>
      {quick.label}
    </button>
  )
}

// 참여 인원이 의미 있는 행동 종류 (입금·제출·만료에는 인원 칸을 보여 주지 않는다)
const CAPACITY_TYPES = ['event', 'ticketing', 'appointment', 'other']

// 공유 전: 참여 가능 인원 미리 넣기. 비워 두면 제한 없음
// 처음에는 작은 버튼만 보이고, 누르거나 이미 인원을 넣었으면 입력 칸을 연다
function CapacityRow({ action, saving, onSave }) {
  const [capacity, setCapacity] = useState(action.capacity ?? '')
  const [open, setOpen] = useState(action.capacity != null)

  function saveCapacity() {
    const value = toCapacity(capacity)
    if (value === undefined) return setCapacity(action.capacity ?? '') // 잘못된 값은 되돌림
    if (value !== action.capacity) onSave(value)
  }

  if (!open) {
    return (
      <button type="button" className="chip action-capacity-open" onClick={() => setOpen(true)}>
        + 참여 인원 제한
      </button>
    )
  }

  return (
    <div className="action-capacity-row">
      <label className="action-capacity">
        참여 가능 인원
        <input
          className="input"
          type="number"
          min="1"
          inputMode="numeric"
          placeholder="제한 없음"
          value={capacity}
          disabled={saving}
          onChange={(e) => setCapacity(e.target.value)}
          onBlur={saveCapacity}
        />
        명
      </label>
      {capacity === '' && <span className="muted">비워 두면 제한 없음</span>}
    </div>
  )
}

// 참여 가능 인원 입력값 → 1 이상의 정수 / 빈칸이면 null(제한 없음) / 그 밖은 undefined(저장 안 함)
function toCapacity(text) {
  if (String(text).trim() === '') return null
  const n = Number(text)
  return Number.isInteger(n) && n >= 1 ? n : undefined
}

const SHOW_NAMES = 3 // 이름은 3명까지 보여 주고 나머지는 "외 N명"

// 공유 중일 때: 완료한 사람, 참여 가능 인원, 안 한 사람
function ShareProgress({ action, share, saving, onCapacity }) {
  const doneNames = share.doneByAction[action.id] ?? []
  const notDone = share.everyone.filter((n) => !doneNames.includes(n))
  const [capacity, setCapacity] = useState(action.capacity ?? '')

  const summary =
    action.capacity != null
      ? `참여 ${doneNames.length}/${action.capacity}명 · 미참여 ${Math.max(0, action.capacity - doneNames.length)}명`
      : `완료 ${doneNames.length}명`

  function saveCapacity() {
    const value = toCapacity(capacity)
    if (value === undefined) return setCapacity(action.capacity ?? '') // 잘못된 값은 되돌림
    if (value === action.capacity) return
    onCapacity(value)
  }

  return (
    <details className="fold action-share">
      <summary>
        <span className="action-share-sum">{summary}</span>
        <span className="chev" aria-hidden="true" />
      </summary>
      <div className="stack">
        {CAPACITY_TYPES.includes(action.type) && (
          <>
            <label className="action-capacity">
              참여 가능 인원
              <input
                className="input"
                type="number"
                min="1"
                inputMode="numeric"
                placeholder="선택"
                value={capacity}
                disabled={saving}
                onChange={(e) => setCapacity(e.target.value)}
                onBlur={saveCapacity}
              />
              명
            </label>
            <span className="muted">넣으면 참여/미참여 인원이 보여요</span>
          </>
        )}

        <div className="action-share-label">완료한 사람</div>
        <Names names={doneNames} empty="아직 없어요" />

        {notDone.length > 0 && (
          <>
            <div className="action-share-label">안 한 사람 (다른 할 일은 체크함)</div>
            <Names names={notDone} none />
          </>
        )}
      </div>
    </details>
  )
}

function Names({ names, empty, none = false }) {
  if (names.length === 0) return <div className="muted">{empty}</div>
  const shown = names.slice(0, SHOW_NAMES)
  const rest = names.length - shown.length
  const cls = `name-pill${none ? ' is-none' : ''}`
  return (
    <div>
      {shown.map((n) => (
        <span key={n} className={cls}>
          {n}
        </span>
      ))}
      {rest > 0 && <span className={cls}>외 {rest}명</span>}
    </div>
  )
}
