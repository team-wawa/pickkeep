// 알림(웹 푸시·이메일) 구독 서버 호출. 요청 모양: HOW_TO_RUN.md "프론트에서 구독하기"
import { apiFetch } from './client'

// 브라우저가 구독할 때 쓰는 서버 공개 키 (VAPID)
export async function getPushPublicKey() {
  const { public_key: key } = await apiFetch('/push-subscriptions/public-key')
  return key
}

// 웹 푸시 구독 저장. subscription: 브라우저 PushSubscription. 같은 브라우저가 다시 보내면 서버가 덮어쓴다
export function savePushSubscription(subscription) {
  return apiFetch('/push-subscriptions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(subscription.toJSON()),
  })
}

// 웹 푸시를 못 받을 때 이메일로 받기
export function saveNotifyEmail(email) {
  return apiFetch('/push-subscriptions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email }),
  })
}

// 알림 끄기 (이 브라우저 구독만)
export function deletePushSubscription(endpoint) {
  return apiFetch('/push-subscriptions', {
    method: 'DELETE',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ endpoint }),
  })
}
