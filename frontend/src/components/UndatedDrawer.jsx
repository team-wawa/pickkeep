import { useEffect, useRef, useState } from 'react'
import { UndatedList } from './UndatedActions'
import { useUndatedActions } from '../hooks/useUndatedActions'
import './UndatedDrawer.css'

// 캘린더의 "날짜 없는 할 일" 버튼 + 누르면 오른쪽에서 나오는 창
// 달력 아래에 두면 스크롤해야 보여서, 보기 전환 옆 버튼으로 올리고 개수를 같이 보여 준다
// 닫기: ✕ 버튼, 창 바깥(어두운 곳) 누르기, Esc. <dialog>라서 열려 있는 동안 포커스가 창 안에 머문다
export default function UndatedDrawer() {
  const actions = useUndatedActions()
  const [open, setOpen] = useState(false)
  const dialogRef = useRef(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  return (
    <>
      <button
        type="button"
        className="chip undated-open"
        aria-haspopup="dialog"
        onClick={() => setOpen(true)}
      >
        날짜 없는 할 일
        <span className={actions.length > 0 ? 'undated-count is-on' : 'undated-count'}>
          {actions.length}
        </span>
      </button>

      <dialog
        ref={dialogRef}
        className="undated-drawer"
        aria-label="날짜 없는 할 일"
        onClose={() => setOpen(false)}
        // 어두운 바깥을 누르면 닫는다 (바깥 클릭은 dialog 자신이 받는다)
        onClick={(e) => e.target === e.currentTarget && setOpen(false)}
      >
        <div className="undated-drawer-body">
          <div className="row">
            <h2 className="section-title">
              날짜 없는 할 일<span className="section-count">{actions.length}개</span>
            </h2>
            <button
              type="button"
              className="undated-close"
              aria-label="닫기"
              onClick={() => setOpen(false)}
            >
              ✕
            </button>
          </div>
          <p className="muted undated-help">
            날짜가 없어 달력에 못 넣은 할 일이에요. 날짜를 넣거나 완료하면 여기서 빠져요
          </p>
          <UndatedList actions={actions} />
        </div>
      </dialog>
    </>
  )
}
