import { useGoBack } from '../hooks/useGoBack'

// 입력 화면 위쪽: "‹ 취소" + 가운데 제목 (행동 수정·추가 등)
export default function FormHeader({ title, fallback }) {
  const goBack = useGoBack(fallback)
  return (
    <div className="form-header">
      <button type="button" className="back-button" onClick={goBack}>
        ‹ 취소
      </button>
      <span className="form-header-title">{title}</span>
      <span className="form-header-space" />
    </div>
  )
}
