import { useState } from 'react'
import { analyzeText } from '../api/analyze'

// 붙여넣은 글 분석 (US-02)
// 화면을 옮겨도 입력한 글·분석 진행·결과가 이어지도록 UploadsProvider(App 맨 위)에서 한 번만 쓴다.
// 화면에서는 useUploads().text 로 꺼내 쓴다.
// status: idle | analyzing | done | failed, startedAt: 분석을 시작한 시각(ms, 지난 시간 표시용)
export function useTextAnalyze() {
  const [text, setText] = useState('')
  const [status, setStatus] = useState('idle')
  const [startedAt, setStartedAt] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  async function analyze() {
    const body = text.trim()
    if (!body || status === 'analyzing') return
    setStatus('analyzing')
    setStartedAt(Date.now())
    setError('')
    setResult(null)
    try {
      setResult(await analyzeText(body))
      setStatus('done')
      setText('') // 끝난 글을 비워서 [분석하기]를 또 눌러 같은 공지가 두 번 저장되지 않게
    } catch (e) {
      setStatus('failed')
      setError(e.message || '분석에 실패했어요') // 실패하면 글은 남겨 두어 다시 누를 수 있게
    } finally {
      setStartedAt(null)
    }
  }

  return { text, setText, status, startedAt, result, error, analyze }
}
