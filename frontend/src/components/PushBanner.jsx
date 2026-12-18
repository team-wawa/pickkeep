import { useState } from 'react'
import { usePushNotifications } from '../hooks/usePushNotifications'
import './PushBanner.css'

// 홈 위쪽 알림 안내 (US-09). 모양은 docs/design/prototype.html 홈의 "알림이 꺼져 있어요"
// - 꺼져 있으면: [알림 켜기] + "알림을 켤 수 없으면 이메일로 받기"
// - 이메일로 받고 있으면: "이메일(…)로 알림을 받고 있어요" + [푸시 켜기]
// - 웹 푸시가 켜져 있으면 아무것도 안 보여 준다
export default function PushBanner() {
  const { status, email, busy, message, turnOn, saveEmail } = usePushNotifications()
  const [mailOpen, setMailOpen] = useState(false)
  const [draft, setDraft] = useState('')

  if (status === 'checking' || status === 'on') return null

  const canPush = status === 'off'

  async function onTurnOn() {
    const ok = await turnOn()
    if (!ok) setMailOpen(true)
  }

  async function onSaveEmail(e) {
    e.preventDefault()
    if (await saveEmail(draft)) {
      setMailOpen(false)
      setDraft('')
    }
  }

  if (email && !mailOpen) {
    return (
      <section className="push-banner" aria-label="알림 설정">
        <div className="push-banner-done">
          <span>
            이메일(<b>{email}</b>)로 알림을 받고 있어요
          </span>
          {canPush && (
            <button
              type="button"
              className="push-banner-btn is-small"
              disabled={busy}
              onClick={onTurnOn}
            >
              푸시 켜기
            </button>
          )}
        </div>
        <button type="button" className="push-banner-link" onClick={() => setMailOpen(true)}>
          이메일 바꾸기
        </button>
        {message && <div className="push-banner-message">{message}</div>}
      </section>
    )
  }

  return (
    <section className="push-banner" aria-label="알림 설정">
      <div className="push-banner-title">알림이 꺼져 있어요</div>
      <div className="muted">{description(status)}</div>

      <div className="push-banner-actions">
        {status !== 'unsupported' && (
          <button
            type="button"
            className="push-banner-btn"
            disabled={busy || status === 'denied'}
            onClick={onTurnOn}
          >
            {busy ? '켜는 중…' : '알림 켜기'}
          </button>
        )}
        <button
          type="button"
          className="push-banner-link"
          aria-expanded={mailOpen}
          onClick={() => setMailOpen((v) => !v)}
        >
          알림을 켤 수 없으면 이메일로 받기
        </button>
      </div>

      {mailOpen && (
        <form className="push-banner-mail" onSubmit={onSaveEmail}>
          <div className="push-banner-mail-row">
            <input
              className="input"
              type="email"
              required
              aria-label="이메일 주소"
              placeholder="이메일 주소"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
            />
            <button
              type="submit"
              className="chip push-banner-save"
              disabled={busy || !draft.trim()}
            >
              저장
            </button>
          </div>
          <div className="muted push-banner-hint">
            웹 푸시를 받을 수 없을 때 이 주소로 보내 드려요.
          </div>
        </form>
      )}

      {message && <div className="push-banner-message">{message}</div>}
    </section>
  )
}

function description(status) {
  if (status === 'denied') {
    return '이 사이트의 알림이 막혀 있어요. 브라우저 설정에서 알림을 허용하거나 이메일로 받아 주세요.'
  }
  if (status === 'unsupported') {
    return '이 브라우저에서는 알림을 켤 수 없어요. 아이폰은 Safari에서 공유 → 홈 화면에 추가한 뒤 켤 수 있어요.'
  }
  return '마감 전에 알려 드리려면 알림을 켜 주세요. 아이폰은 Safari에서 공유 → 홈 화면에 추가한 뒤 켤 수 있어요.'
}
