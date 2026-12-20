// 저장 장소를 다루는 작은 함수들 (일정의 장소 담기 #160, 근처 찾기 #161)

// 카카오맵 검색 주소 (API 키 없이 검색 화면으로 보낸다)
export function mapSearchUrl(query) {
  return `https://map.kakao.com/link/search/${encodeURIComponent(query)}`
}

// 비교용 글자: 앞뒤·중간 공백을 없앤다 ("강남역  고깃집" 과 "강남역 고깃집" 을 같게)
function plain(text) {
  return String(text ?? '').replace(/\s+/g, '')
}

// 저장 장소 목록에서 이 장소(일정에 적힌 장소 글자)를 담아 둔 것을 찾는다. 없으면 undefined
// 일정에서 담으면 장소 이름과 주소에 같은 글자가 들어가므로 둘 다 본다
export function findSavedPlace(places, location) {
  const target = plain(location)
  if (!target) return undefined
  return places.find((p) => plain(p.title) === target || plain(p.location) === target)
}
