import { useEffect, useState } from 'react'
import { getUndatedActions } from '../api/actions'

// 날짜가 없고 아직 안 끝낸 행동 목록 (홈 "날짜 없는 할 일" 칸, 캘린더 옆 창 공용)
// 못 불러오면 빈 목록으로 둔다
export function useUndatedActions() {
  const [actions, setActions] = useState([])

  useEffect(() => {
    getUndatedActions()
      .then(setActions)
      .catch(() => setActions([]))
  }, [])

  return actions
}
