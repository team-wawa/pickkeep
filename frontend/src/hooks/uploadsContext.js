import { createContext, useContext } from 'react'

// + 탭의 올린 캡처 목록과 붙여넣은 글 분석(.text). 화면을 옮겨도 사라지지 않게 App 맨 위(UploadsProvider)에 둔다
export const UploadsContext = createContext(null)

export function useUploads() {
  const value = useContext(UploadsContext)
  if (!value) throw new Error('UploadsProvider 안에서만 쓸 수 있어요')
  return value
}
