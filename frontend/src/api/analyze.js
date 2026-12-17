// 서버 호출은 전부 api/ 폴더에 둔다. (나중에 앱으로 옮길 때 그대로 복사)
import { apiFetch } from './client'

// 스크린샷 1장을 분석한다. 로그인 토큰은 apiFetch가 붙여 준다.
export function analyzeScreenshot(file) {
  const formData = new FormData()
  formData.append('file', file)

  return apiFetch('/analyze', { method: 'POST', body: formData })
}

// 붙여넣은 글을 분석한다. 결과 형식은 analyzeScreenshot과 같다.
export function analyzeText(text) {
  const formData = new FormData()
  formData.append('text', text)

  return apiFetch('/analyze', { method: 'POST', body: formData })
}
