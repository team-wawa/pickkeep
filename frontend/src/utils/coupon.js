// 쿠폰인지 (#127): 기프티콘 원본의 만료(expiry) 행동만 쿠폰으로 본다.
// 공지의 "서류 유효기간 만료" 같은 만료 행동이 쿠폰 보관함에 섞이지 않게.
// 원본 종류를 모르면(예전 서버 응답) 만료 행동이면 쿠폰으로 본다.
export function isCoupon(action) {
  if (action.type !== 'expiry' || !action.datetime) return false
  return !action.captureCategory || action.captureCategory === 'gifticon'
}
