import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getUndatedActions } from '../api/actions'
import { paths } from '../routes'
import { colorGroupOf } from '../utils/actionColors'
import { actionTypeLabel } from '../utils/actionLabels'

// "날짜 없는 할 일" 칸 (홈 이번 주 일정 아래, 캘린더 맨 아래 공용)
// 날짜가 없어 홈 일정·캘린더·쿠폰 탭에 안 나오는 행동을 늘 펼쳐서 보여 준다. 예) 유효기간이 안 보이는 기프티콘
// 장소 "가보기"는 저장 장소 탭에서 보므로 서버가 빼고 보낸다 (GET /actions/undated)
// 카드를 누르면 원본 상세. 날짜를 넣거나 완료하면 이 칸에서 빠진다
export default function UndatedActions() {
  const [actions, setActions] = useState([])

  useEffect(() => {
    getUndatedActions()
      .then(setActions)
      .catch(() => setActions([]))
  }, [])

  return (
    <section className="stack" aria-label="날짜 없는 할 일">
      <h2 className="section-title">
        날짜 없는 할 일<span className="section-count">{actions.length}개</span>
      </h2>
      {actions.length === 0 ? (
        <div className="empty">날짜 없는 할 일이 없어요</div>
      ) : (
        actions.map((a) => <UndatedCard key={a.id} action={a} />)
      )}
    </section>
  )
}

// 기프티콘은 유효기간을 넣으라고 노란 카드로 알린다
function UndatedCard({ action }) {
  const gifticon = action.captureCategory === 'gifticon'
  const source = action.captureTitle !== action.title && action.captureTitle
  return (
    <Link to={paths.capture(action.captureId)} className={gifticon ? 'card is-warn' : 'card'}>
      <div className="row">
        <span className="badge" data-kind={colorGroupOf(action.type)}>
          {actionTypeLabel(action.type)}
        </span>
        <span className="muted">날짜 없음</span>
      </div>
      <div className="card-title">{action.title}</div>
      {source && <div className="muted">{source}</div>}
      {gifticon && (
        <div className="muted">유효기간을 넣으면 쿠폰 탭에 모아 두고 만료 전에 알려 드려요</div>
      )}
    </Link>
  )
}
