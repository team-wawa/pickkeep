// 익명 로그인. 회원가입 없이 기기마다 사용자를 하나 만들어 구분한다.
// 로그인 정보는 브라우저에 저장되므로 새로고침해도 같은 사용자로 유지된다.
import { supabase } from './supabase'

let signingIn = null

// 로그인돼 있지 않으면 익명 로그인한다. 여러 곳에서 동시에 불러도 로그인은 한 번만 한다.
export function ensureSignedIn() {
  if (!supabase) return Promise.resolve(null)
  if (!signingIn) {
    signingIn = (async () => {
      const { data } = await supabase.auth.getSession()
      if (data.session) return data.session

      const { data: signedIn, error } = await supabase.auth.signInAnonymously()
      if (error) throw error
      return signedIn.session
    })().catch((error) => {
      signingIn = null // 실패하면 다음에 다시 시도할 수 있게
      throw error
    })
  }
  return signingIn
}

// 백엔드에 보낼 로그인 토큰. 만료되면 Supabase가 알아서 새 토큰으로 바꿔 준다.
export async function getAccessToken() {
  if (!supabase) return null
  await ensureSignedIn()
  const { data } = await supabase.auth.getSession()
  return data.session?.access_token ?? null
}
