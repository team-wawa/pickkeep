import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { createAction } from '../api/actions'
import ActionForm from '../components/ActionForm'
import FormHeader from '../components/FormHeader'
import { useGoBack } from '../hooks/useGoBack'
import { paths } from '../routes'
import './ActionPages.css'

// 행동 추가 (US-06). 모양은 docs/design/screens/13-action-new.png
// 주소: /captures/:captureId/actions/new
// 종류를 고르면 알림 시점이 자동으로 들어간다. 직접 추가한 행동은 confidence high
// 추가 후: 이전 화면(원본 상세)으로
export default function ActionNewPage() {
  const { captureId } = useParams()
  const goBack = useGoBack(paths.capture(captureId))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function add(values) {
    setSaving(true)
    setError('')
    try {
      await createAction(captureId, { ...values, confidence: 'high', editedByUser: true })
      goBack()
    } catch {
      setError('추가하지 못했어요. 잠시 뒤 다시 해 주세요')
      setSaving(false)
    }
  }

  return (
    <main className="app action-page">
      <FormHeader title="행동 추가" fallback={paths.capture(captureId)} />
      <ActionForm submitLabel="추가하기" saving={saving} onSubmit={add} />
      {error && <div className="error action-page-small">{error}</div>}
    </main>
  )
}
