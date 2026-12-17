// Supabase 연결. 프론트에서는 익명 로그인에만 쓴다. (데이터 조회·저장은 전부 백엔드 API로)
// 공개용 키(publishable / anon)만 쓰므로 브라우저에 노출돼도 괜찮다.
import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY

// 값이 없으면 로그인 없이 동작한다. (키 없이 화면만 만들 때)
export const supabase = url && key ? createClient(url, key) : null
