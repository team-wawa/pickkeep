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
