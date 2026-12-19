// 행동 종류 → 색 묶음 (캘린더 점, 카드 배지, 달력 아래 범례가 같이 쓴다)
// 비슷한 종류는 한 색으로 묶는다. 색 값은 styles/tokens.css 의 --c-act-* 에 있다
export const COLOR_GROUPS = [
  { key: 'submit', label: '제출', types: ['submission'] },
  { key: 'money', label: '입금·환불', types: ['payment', 'refund'] },
  { key: 'event', label: '티켓팅·행사', types: ['ticketing', 'event'] },
  { key: 'meet', label: '약속', types: ['appointment'] },
  { key: 'expiry', label: '만료', types: ['expiry'] },
  { key: 'other', label: '기타', types: ['other'] },
]

const GROUP_OF = Object.fromEntries(
  COLOR_GROUPS.flatMap((group) => group.types.map((type) => [type, group.key])),
)

// action_type → 묶음 key. 모르는 종류는 other
export function colorGroupOf(type) {
  return GROUP_OF[type] || 'other'
}
