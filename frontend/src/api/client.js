// 백엔드 호출 공용 함수. 모든 API 호출은 이 함수를 거친다.
// - 로그인 토큰을 Authorization 헤더에 자동으로 붙인다
// - 실패하면 서버가 보낸 에러 메시지(detail)를 꺼내서 Error로 던진다
import { getAccessToken } from './auth'

export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export async function apiFetch(path, options = {}) {
  let token
  try {
    token = await getAccessToken()
  } catch {
    throw new Error('로그인에 실패했어요. 새로고침 후 다시 시도해 주세요.')
  }

  const headers = new Headers(options.headers)
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const res = await fetch(`${API_URL}${path}`, { ...options, headers })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `서버 오류 (${res.status})`)
  }
  if (res.status === 204) return null // 응답 본문이 없음 (삭제 등)
  return res.json()
}
