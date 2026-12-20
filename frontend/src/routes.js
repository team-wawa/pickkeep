// 화면 주소는 전부 여기에 모아 둔다. (주소를 바꿀 때 이 파일만 고치면 됨)
// 화면 목록과 이동 흐름: docs/frontend-architecture.md 3·4장

export const paths = {
  // 하단 탭 화면
  home: '/',
  calendar: '/calendar',
  add: '/add',
  places: '/places',
  coupons: '/coupons',

  // + 탭에서 들어가는 화면
  manualEntry: '/add/manual', // 직접 등록 (할 일·약속) · 직접 입력 (분석 실패한 캡처)
  // 직접 등록 화면을 종류 "약속"으로 연다 (US-10). date: 'YYYY-MM-DD' 를 주면 그 날로 채운다
  appointmentNew: (date) => `/add/manual?type=appointment${date ? `&date=${date}` : ''}`,
  // 직접 등록 화면을 종류 "장소"로 연다. area: 동네 이름을 주면 동네 칸을 채운다 (약속 상세의 [장소 저장하기])
  placeNew: (area) => `/add/manual?type=place${area ? `&area=${encodeURIComponent(area)}` : ''}`,

  // 원본 상세와 그 안에서 들어가는 화면
  capture: (captureId) => `/captures/${captureId}`,
  actionNew: (captureId) => `/captures/${captureId}/actions/new`,
  shareSetup: (captureId) => `/captures/${captureId}/share`,
  actionEdit: (actionId) => `/actions/${actionId}/edit`,
  accountCompare: (actionId) => `/actions/${actionId}/compare`,

  // 공유 열람 (로그인 없이 링크로만 열림, 하단 탭 없음)
  shareView: (token) => `/s/${token}`,
}
