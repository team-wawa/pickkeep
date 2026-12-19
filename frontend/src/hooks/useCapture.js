import { useCallback, useEffect, useState } from 'react'
import { getCapture } from '../api/captures'
import { getShareStatus } from '../api/shareStatus'

// 원본 상세 데이터: 원본 + 행동들 + (공지면) 현황판
// 행동 하나가 바뀌면 replaceAction()으로 목록 안에서만 바꾼다 (다시 불러오지 않음)
export function useCapture(captureId) {
  const [capture, setCapture] = useState(null)
  const [share, setShare] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await getCapture(captureId)
      setCapture(data)
      setShare(data.category === 'notice' ? await getShareStatus(captureId) : null)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [captureId])

  useEffect(() => {
    load()
  }, [load])

  const replaceAction = useCallback((updated) => {
    setCapture((c) => ({
      ...c,
      actions: c.actions.map((a) => (a.id === updated.id ? { ...a, ...updated } : a)),
    }))
  }, [])

  const refreshShare = useCallback(async () => {
    setShare(await getShareStatus(captureId))
  }, [captureId])

  return { capture, setCapture, share, loading, error, reload: load, replaceAction, refreshShare }
}
