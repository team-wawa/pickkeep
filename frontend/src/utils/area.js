// 동네 이름 비교 (#124). "성수", "성수동", "성수역"을 같은 동네로 본다.
// 서버 backend/app/services/area.py 의 area_key() 와 같은 규칙이다. 한쪽을 바꾸면 같이 바꾼다.
const SUFFIXES = ['역', '동']

// 비교용 동네 이름. 공백을 없애고 끝의 '역'·'동'을 뗀다 (떼고 2글자 이상 남을 때만). 비어 있으면 ''
// 예) '성수동' → '성수', '성수역' → '성수', '명동' → '명동'
export function areaKey(name) {
  let key = String(name ?? '').replace(/\s+/g, '')
  for (const suffix of SUFFIXES) {
    if (key.endsWith(suffix) && key.length - suffix.length >= 2) key = key.slice(0, -suffix.length)
  }
  return key
}

// 동네 이름표 색 (#169). 색 값은 styles/tokens.css 의 --c-area-1 ~ --c-area-8
const AREA_COLOR_COUNT = 8

// 글자 → 숫자. 같은 이름은 언제나 같은 숫자
function hash(text) {
  let h = 0
  for (const ch of text) h = (h * 31 + ch.codePointAt(0)) >>> 0
  return h
}

// 동네 이름들 → Map(동네 → 색 번호 1~8). areas 는 먼저 저장한 동네부터 넘긴다
// - 색은 이름으로 정해서, 장소를 더 저장하거나 순서가 바뀌어도 그대로다
// - 앞 동네와 색이 겹치면 다음 빈 색으로 옮긴다. 동네가 8개를 넘으면 색을 돌려 쓴다
export function areaColors(areas) {
  const colors = new Map()
  const used = new Set()
  for (const area of areas) {
    let n = hash(area) % AREA_COLOR_COUNT
    if (used.size < AREA_COLOR_COUNT) {
      while (used.has(n)) n = (n + 1) % AREA_COLOR_COUNT
    }
    used.add(n)
    colors.set(area, n + 1)
  }
  return colors
}
