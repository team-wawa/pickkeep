// action_type → 화면에 보이는 이름 (docs/ai-output-format.md action_type 종류)
const LABELS = {
  submission: '제출',
  payment: '입금',
  refund: '환불',
  ticketing: '티켓팅',
  event: '행사',
  appointment: '약속',
  expiry: '만료',
  visit: '방문',
  other: '기타',
}

export function actionTypeLabel(type) {
  return LABELS[type] || '기타'
}

// captures.category → 화면에 보이는 이름
const CATEGORY_LABELS = {
  notice: '공지',
  chat: '대화·약속',
  gifticon: '기프티콘',
  ticket: '티켓',
  place: '장소',
  other: '기타',
}

export function categoryLabel(category) {
  return CATEGORY_LABELS[category] || '기타'
}

// 기한이 있는 종류: 날짜 뒤에 "까지"를 붙인다
export const DEADLINE_TYPES = ['submission', 'payment', 'refund', 'expiry']
