import { useState } from 'react'
import { useLocation } from 'react-router-dom'
import AccountCheck from '../components/AccountCheck'
import { useGoBack } from '../hooks/useGoBack'

// 계좌번호 원본 대조 (US-13). 모양은 docs/design/screens/14-account-compare.png
// 주소: /actions/:actionId/compare
// 원본 상세의 [계좌번호 복사]가 계좌번호·근거 문장·원본 이미지를 함께 넘겨준다
// [원본과 같아요, 복사하기] → 복사 → 이전 화면(원본 상세)으로
export default function AccountComparePage() {
  const data = useLocation().state
  const goBack = useGoBack()
  const [notice, setNotice] = useState('')

  async function copy() {
    try {
      await navigator.clipboard.writeText(data.value)
      setNotice('복사됐어요')
      setTimeout(goBack, 800)
    } catch {
      setNotice('복사하지 못했어요')
    }
  }

  return (
    <div className="sheet-backdrop" onClick={goBack}>
      <div
        className="sheet"
        role="dialog"
        aria-label="계좌번호 원본 대조"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="sheet-handle" />
        <h1 className="sheet-title">원본과 일치하는지 확인하세요</h1>

        {data?.value ? (
          <>
            <p className="muted sheet-text">
              AI가 이미지에서 읽은 계좌번호예요. 잘못 읽었을 수 있으니 원본과 한 번 비교해 주세요.
            </p>
            <AccountCheck imageUrl={data.imageUrl} evidence={data.evidence} value={data.value} />
            <button type="button" className="btn btn-primary" onClick={copy}>
              원본과 같아요, 복사하기
            </button>
          </>
        ) : (
          <div className="empty">원본 상세에서 [계좌번호 복사]를 눌러 다시 열어 주세요</div>
        )}

        <button type="button" className="btn btn-ghost" onClick={goBack}>
          닫기
        </button>
        {notice && <div className="sheet-toast">{notice}</div>}
      </div>
    </div>
  )
}
