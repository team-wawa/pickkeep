import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { createShare } from '../api/shareStatus'
import AccountCheck from '../components/AccountCheck'
import { useCapture } from '../hooks/useCapture'
import { useGoBack } from '../hooks/useGoBack'
import { paths } from '../routes'
import './ShareSetupPage.css'

// 공유하기 전 설정 (US-15). 모양은 docs/design/screens/17-share-setup.png
// 주소: /captures/:captureId/share  (공지 원본에서만 들어온다)
// - 받는 사람에게 보이는 것 / 안 보이는 것 안내
// - 계좌번호 포함 여부. 포함하면 여기서 원본과 대조하고 확인 체크해야 링크를 만들 수 있다
// - [링크 만들고 복사하기] → 링크 복사 → 이전 화면(원본 상세)으로. 원본 상세는 "공유 중"으로 바뀐다
export default function ShareSetupPage() {
  const { captureId } = useParams()
  const goBack = useGoBack(paths.capture(captureId))
  const { capture, loading, error } = useCapture(captureId)
  const [includeAccount, setIncludeAccount] = useState(false)
  const [checked, setChecked] = useState(false)
  const [making, setMaking] = useState(false)
  const [notice, setNotice] = useState('')

  const account = capture && findAccount(capture.actions)
  const needCheck = includeAccount && !checked

  async function make() {
    setMaking(true)
    setNotice('')
    try {
      const { url } = await createShare(captureId, { includeAccount })
      // 링크는 만들어졌지만 복사가 막힐 때가 있다 (아이폰 사파리는 기다린 뒤 복사를 막기도 함)
      const copied = await navigator.clipboard
        .writeText(url)
        .then(() => true)
        .catch(() => false)
      setNotice(
        copied
          ? '링크를 복사했어요. 단톡방에 붙여넣어 주세요'
          : '링크를 만들었어요. 원본 상세에서 [공유 링크 복사]를 눌러 주세요',
      )
      setTimeout(goBack, copied ? 1200 : 2500)
    } catch {
      setNotice('링크를 만들지 못했어요. 잠시 뒤 다시 해 주세요')
      setMaking(false)
    }
  }

  return (
    <div className="sheet-backdrop" onClick={goBack}>
      <div
        className="sheet"
        role="dialog"
        aria-label="단톡방에 공유하기"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="sheet-handle" />
        <div>
          <h1 className="sheet-title">단톡방에 공유하기</h1>
          {capture && <div className="muted share-setup-sub">{capture.title}</div>}
        </div>

        {loading && <div className="empty">불러오는 중…</div>}
        {error && <div className="empty">공지를 불러오지 못했어요</div>}

        {capture && (
          <>
            <div className="share-setup-info">
              <div className="share-setup-info-title">받는 사람에게 보여요</div>
              <div>제목·요약, 할 일 {capture.actions.length}개와 기한, 실행 버튼</div>
              <div className="share-setup-info-title">보이지 않아요</div>
              <div>원본 이미지, 근거 문장, 주최자</div>
            </div>

            {account && (
              <>
                <label className="share-setup-option">
                  <input
                    type="checkbox"
                    checked={includeAccount}
                    onChange={(e) => setIncludeAccount(e.target.checked)}
                  />
                  <span>
                    <span className="share-setup-option-title">계좌번호도 함께 공유하기</span>
                    <span className="muted">받는 사람이 바로 복사할 수 있어요</span>
                  </span>
                </label>

                {includeAccount && (
                  <div className="share-setup-compare">
                    <div className="share-setup-warn-title">공유하기 전에 원본과 대조해 주세요</div>
                    <div className="share-setup-warn-text">
                      받는 사람 화면에는 원본이 보이지 않아서, 여기서 한 번만 확인하면 돼요.
                    </div>
                    <AccountCheck
                      imageUrl={capture.imageUrl}
                      evidence={account.evidence}
                      value={account.value}
                      valueLabel="공유될 계좌번호"
                    />
                    <label className="share-setup-confirm">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={(e) => setChecked(e.target.checked)}
                      />
                      원본과 같은 계좌번호인지 확인했어요
                    </label>
                  </div>
                )}
              </>
            )}

            {needCheck && (
              <div className="share-setup-need">계좌번호를 확인해야 링크를 만들 수 있어요</div>
            )}
            <button
              type="button"
              className="btn btn-primary"
              disabled={needCheck || making}
              onClick={make}
            >
              링크 만들고 복사하기
            </button>
          </>
        )}

        <button type="button" className="btn share-setup-cancel" onClick={goBack}>
          취소
        </button>
        {notice && <div className="sheet-toast">{notice}</div>}
      </div>
    </div>
  )
}

// 계좌번호 복사 버튼이 있는 첫 행동 → { value, evidence }
function findAccount(actions) {
  for (const a of actions) {
    const q = a.quickActions.find((x) => x.type === 'copy' && x.label.includes('계좌'))
    if (q) return { value: q.value, evidence: a.evidence }
  }
  return null
}
