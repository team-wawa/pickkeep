import { useEffect, useState } from 'react'

// startedAt(ms)부터 지난 초. 1초마다 다시 그린다. startedAt이 없으면 0
export function useElapsedSeconds(startedAt) {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    if (!startedAt) return
    setNow(Date.now())
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [startedAt])

  return startedAt ? Math.max(0, Math.floor((now - startedAt) / 1000)) : 0
}

// 이 시간(초)이 지나면 "오래 걸리고 있어요" 안내를 보여 준다
export const SLOW_SECONDS = 20
