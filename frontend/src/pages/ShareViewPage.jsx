import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { checkSharedAction, getSharedPage } from '../api/shares'
import { actionTypeLabel } from '../utils/actionLabels'
import { formatDateTime } from '../utils/date'
import './ShareViewPage.css'

// 공유 열람 (US-15, US-16). 모양은 docs/design/screens/18-share-view.png
// 로그인 없이 단톡방 링크로만 여는 화면. 하단 탭·뒤로 버튼 없음
// 주소: /s/:token
// 보여주는 데이터: 공유된 원본의 제목, 요약, 행동, 실행 버튼 (원본 이미지·evidence·organizer 는 숨김)
// - 닉네임 입력: 같은 기기에서 다시 열면 그대로 보이도록 기기에 저장
// - 행동별 완료 체크 (닉네임이 있어야 체크할 수 있다)
// - 실행 버튼: 계좌번호 복사·링크 열기·전화 걸기
const NICKNAME_KEY = 'share-nickname'

function loadNickname() {
  try {
    return localStorage.getItem(NICKNAME_KEY) || ''
  } catch {
    return ''
  }
}

function saveNickname(value) {
  try {
    localStorage.setItem(NICKNAME_KEY, value)
  } catch {
    // 저장이 막힌 브라우저에서는 이번 화면에서만 쓴다
  }
}

export default function ShareViewPage() {
  const { token } = useParams()
  const [page, setPage] = useState(null)
  const [error, setError] = useState(null) // 'gone' | 'failed'
  const [nickname, setNickname] = useState(loadNickname)
  const [notice, setNotice] = useState('') // 체크 관련 안내 문구

  useEffect(() => {
    let alive = true
    getSharedPage(token)
      .then((data) => alive && setPage(data))
      .catch((e) => alive && setError(e.status === 404 || e.status === 410 ? 'gone' : 'failed'))
    return () => {
      alive = false
    }
  }, [token])

  const name = nickname.trim()

  function handleNickname(value) {
    setNickname(value)
    saveNickname(value)
    setNotice('')
  }

  async function handleCheck(action, done) {
    if (!name) {
      setNotice('닉네임을 먼저 입력해 주세요')
      return
    }
    setNotice('')
    const update = (list) =>
      page.actions.map((a) => (a.id === action.id ? { ...a, checkedBy: list } : a))
    const others = action.checkedBy.filter((n) => n !== name)
    setPage({ ...page, actions: update(done ? [...others, name] : others) }) // 먼저 화면에 반영
    try {
      const checkedBy = await checkSharedAction(token, {
        actionId: action.id,
        nickname: name,
        done,
      })
      setPage((p) => ({
        ...p,
        actions: p.actions.map((a) => (a.id === action.id ? { ...a, checkedBy } : a)),
      })) // 서버가 돌려준 최신 목록으로 맞춤
    } catch (e) {
      setPage((p) => ({ ...p, actions: p.actions.map((a) => (a.id === action.id ? action : a)) }))
      setNotice(e.status === 409 ? '참여 인원이 다 찼어요' : '저장하지 못했어요. 다시 눌러 주세요')
    }
  }

  if (error) {
    return (
      <main className="app share-page">
        <div className="empty">
          {error === 'gone' ? '없어졌거나 기간이 지난 링크예요' : '공지를 불러오지 못했어요'}
        </div>
      </main>
    )
  }

  if (!page) {
    return (
      <main className="app share-page">
        <div className="empty">불러오는 중…</div>
      </main>
    )
  }

  return (
    <main className="app share-page stack">
      <p className="muted">공유된 공지</p>
      <h1 className="page-title">{page.title}</h1>
      {page.summary && <p className="share-summary">{page.summary}</p>}

      <div className="card card-lg">
        <label className="field">
          <span className="share-label">닉네임을 입력하고 한 일을 체크하세요</span>
          <input
            className="input"
            value={nickname}
            onChange={(e) => handleNickname(e.target.value)}
            placeholder="예: 하늘"
            maxLength={20}
          />
        </label>
        {notice && <p className="share-notice">{notice}</p>}
      </div>

      {page.actions.map((a) => (
        <SharedActionCard
          key={a.id}
          action={a}
          checked={Boolean(name) && a.checkedBy.includes(name)}
          onCheck={(done) => handleCheck(a, done)}
        />
      ))}
    </main>
  )
}

// 행동 1개: 종류 배지, 날짜, 제목, 준비물·조건, 실행 버튼, 완료 체크
function SharedActionCard({ action, checked, onCheck }) {
  const dateText = action.datetime
    ? `${formatDateTime(action.datetime, action.allDay)}${action.allDay ? '까지' : ''}`
    : ''

  return (
    <div className="card card-lg">
      <div className="row">
        <span className="badge">{actionTypeLabel(action.type)}</span>
        <span className="muted">{dateText}</span>
      </div>
      <h2 className="share-action-title">{action.title}</h2>
      {action.note && <span className="muted">{action.note}</span>}

      <div className="share-buttons">
        {action.quickActions.map((qa, i) => (
          <QuickButton key={i} qa={qa} />
        ))}
      </div>

      <label className="share-check">
        <input type="checkbox" checked={checked} onChange={(e) => onCheck(e.target.checked)} />
        완료했어요
      </label>
    </div>
  )
}

// 실행 버튼. type: link(열기) · call(전화) · copy(복사)
function QuickButton({ qa }) {
  const [copied, setCopied] = useState(false)

  if (qa.type === 'link') {
    // javascript: 같은 주소가 들어오면 눌렀을 때 코드가 실행되므로 http(s)만 버튼으로 보여준다
    if (!isWebUrl(qa.value)) return null
    return (
      <a className="chip" href={qa.value} target="_blank" rel="noopener noreferrer">
        {qa.label}
      </a>
    )
  }
  if (qa.type === 'call') {
    return (
      <a className="chip" href={`tel:${qa.value}`}>
        {qa.label}
      </a>
    )
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText(qa.value)
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    } catch {
      // 복사가 막힌 브라우저에서는 아무 일도 하지 않는다
    }
  }
  return (
    <button type="button" className="chip" onClick={copy}>
      {copied ? '복사했어요' : qa.label}
    </button>
  )
}

// http:// 또는 https://로 시작하는 주소만 true
function isWebUrl(value) {
  return /^https?:\/\//i.test(String(value ?? '').trim())
}
