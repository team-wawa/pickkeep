import './AccountCheck.css'

// 계좌번호 원본 대조 상자 (US-13). 계좌번호 복사 화면과 공유 전 설정에서 같이 쓴다
// - 원본 이미지(확대해서 볼 수 있게 스크롤)와 근거 문장
// - AI가 읽은 계좌번호 (복사·공유될 내용)
export default function AccountCheck({ imageUrl, evidence, value, valueLabel = '복사할 내용' }) {
  return (
    <div className="account-check">
      <div className="account-check-label">원본 이미지</div>
      {imageUrl ? (
        <div className="account-check-image">
          <img src={imageUrl} alt="원본 이미지" />
        </div>
      ) : (
        <div className="muted">원본 이미지가 없어요</div>
      )}
      {evidence && <div className="evidence-box">“{evidence}”</div>}

      <div className="account-check-label">{valueLabel}</div>
      <div className="account-check-value">{value}</div>
    </div>
  )
}
