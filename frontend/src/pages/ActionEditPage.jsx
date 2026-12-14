import { useState } from 'react'
import { useLocation } from 'react-router-dom'
import { deleteAction, updateAction } from '../api/actions'
import ActionForm from '../components/ActionForm'
import FormHeader from '../components/FormHeader'
import { useGoBack } from '../hooks/useGoBack'
import './ActionPages.css'

// 행동 수정 (US-06). 모양은 docs/design/screens/12-action-edit.png
// 주소: /actions/:actionId/edit
// 고칠 행동은 원본 상세의 [수정] 링크가 함께 넘겨준다 (행동 1개를 따로 가져오는 API가 없어서)
// 저장·삭제 후: 이전 화면(원본 상세)으로
export default function ActionEditPage() {
  const action = useLocation().state?.action
  const goBack = useGoBack()
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [asking, setAsking] = useState(false)

  if (!action) {
    return (
      <main className="app action-page">
        <FormHeader title="행동 수정" />
        <div className="empty">원본 상세에서 [수정]을 눌러 다시 열어 주세요</div>
      </main>
    )
  }

  async function run(job) {
    setSaving(true)
    setError('')
    try {
      await job()
      goBack()
    } catch {
      setError('저장하지 못했어요. 잠시 뒤 다시 해 주세요')
      setSaving(false)
    }
  }

  return (
    <main className="app action-page">
      <FormHeader title="행동 수정" />
      <ActionForm
        initial={action}
        submitLabel="저장"
        saving={saving}
        // 사용자가 직접 고친 행동은 "확인이 필요해요"를 끈다
        onSubmit={(values) => run(() => updateAction(action.id, { ...values, editedByUser: true }))}
      />
      {error && <div className="error action-page-small">{error}</div>}

      {asking ? (
        <div className="card card-lg action-page-confirm">
          <div className="card-title">이 행동을 삭제할까요?</div>
          <div className="muted">예약된 알림도 함께 삭제돼요.</div>
          <div className="action-page-buttons">
            <button type="button" className="btn btn-ghost" onClick={() => setAsking(false)}>
              취소
            </button>
            <button
              type="button"
              className="btn action-page-delete-confirm"
              disabled={saving}
              onClick={() => run(() => deleteAction(action.id))}
            >
              삭제
            </button>
          </div>
        </div>
      ) : (
        <button type="button" className="btn action-page-delete" onClick={() => setAsking(true)}>
          이 행동 삭제
        </button>
      )}
    </main>
  )
}
