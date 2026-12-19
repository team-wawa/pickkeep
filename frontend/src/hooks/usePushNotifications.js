import { useEffect, useState } from 'react'
import { getPushPublicKey, saveNotifyEmail, savePushSubscription } from '../api/push'

// 알림 켜기 (US-09, docs/frontend-architecture.md 8장)
// [알림 켜기] → 브라우저 허용 창 → 웹 푸시 구독 → 서버에 저장. 켤 수 없으면 이메일로 받기
//
// status
// - checking: 확인 중 (아무것도 안 보여 줌)
// - unsupported: 이 브라우저는 웹 푸시가 안 됨 (아이폰은 홈 화면에 추가하기 전)
// - denied: 사용자가 알림을 막음 (브라우저 설정에서만 풀 수 있음)
// - off: 아직 안 켬
// - on: 켜져 있음
const SW_URL = '/sw.js'
const EMAIL_KEY = 'notify-email' // 이메일은 서버에서 다시 읽을 API가 없어 이 기기에 기억해 둔다

export function isPushSupported() {
  return (
    typeof window !== 'undefined' &&
    'serviceWorker' in navigator &&
    'PushManager' in window &&
    'Notification' in window
  )
}

// 앱이 켜질 때 서비스 워커를 등록해 둔다 (main.jsx). 웹 푸시가 안 되는 브라우저면 아무것도 안 함
export function registerServiceWorker() {
  if (!isPushSupported()) return
  navigator.serviceWorker
    .register(SW_URL)
    .catch((error) => console.error('[서비스 워커 등록 실패]', error))
}

// 이 페이지를 연 뒤 한 번만 구독 정보를 서버에 다시 보낸다
// (익명 로그인 사용자가 바뀌었거나, 예전에 저장이 실패했을 때 맞춰 두려고. 서버는 같은 브라우저면 덮어씀)
let resynced = false

export function usePushNotifications() {
  const [status, setStatus] = useState('checking')
  const [email, setEmail] = useState(() => localStorage.getItem(EMAIL_KEY) || '')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    let cancelled = false
    checkStatus().then((s) => {
      if (!cancelled) setStatus(s)
    })
    return () => {
      cancelled = true
    }
  }, [])

  async function turnOn() {
    setMessage('')
    if (!isPushSupported()) {
      setStatus('unsupported')
      setMessage('이 브라우저에서는 알림을 켤 수 없어요. 이메일로 받아 주세요.')
      return false
    }
    setBusy(true)
    try {
      // 허용 창은 버튼을 누른 바로 그때 띄워야 해서 다른 일보다 먼저 묻는다 (사파리)
      const permission = await Notification.requestPermission()
      if (permission !== 'granted') {
        setStatus(permission === 'denied' ? 'denied' : 'off')
        setMessage('알림이 허용되지 않았어요. 브라우저 설정에서 이 사이트의 알림을 허용해 주세요.')
        return false
      }
      const registration = await navigator.serviceWorker.register(SW_URL)
      await navigator.serviceWorker.ready
      const serverKey = base64UrlToBytes(await getPushPublicKey())
      let subscription = await registration.pushManager.getSubscription()
      // 예전 키로 만든 구독이면 서버가 보낸 알림을 받을 수 없어서 지우고 새로 구독한다
      if (subscription && !sameKey(subscription, serverKey)) {
        await subscription.unsubscribe()
        subscription = null
      }
      subscription ||= await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: serverKey,
      })
      await savePushSubscription(subscription)
      resynced = true
      setStatus('on')
      return true
    } catch (error) {
      console.error('[알림 켜기 실패]', error)
      setMessage('알림을 켜지 못했어요. 잠시 뒤 다시 해 주세요.')
      return false
    } finally {
      setBusy(false)
    }
  }

  async function saveEmail(value) {
    setMessage('')
    setBusy(true)
    try {
      await saveNotifyEmail(value.trim())
      localStorage.setItem(EMAIL_KEY, value.trim())
      setEmail(value.trim())
      return true
    } catch (error) {
      setMessage(error.message || '이메일을 저장하지 못했어요.')
      return false
    } finally {
      setBusy(false)
    }
  }

  return { status, email, busy, message, turnOn, saveEmail }
}

// 처음 화면이 열릴 때: 이미 구독돼 있으면 on
async function checkStatus() {
  if (!isPushSupported()) return 'unsupported'
  if (Notification.permission === 'denied') return 'denied'
  if (Notification.permission !== 'granted') return 'off'
  try {
    const registration = await navigator.serviceWorker.getRegistration(SW_URL)
    const subscription = registration && (await registration.pushManager.getSubscription())
    if (!subscription) return 'off'
    // 서버 키가 바뀌었으면 이 구독으로는 못 받으니 꺼진 것으로 보고 [알림 켜기]로 다시 구독하게 한다
    const serverKey = await getPushPublicKey().then(base64UrlToBytes, () => null)
    if (serverKey && !sameKey(subscription, serverKey)) return 'off'
    if (!resynced) {
      resynced = true
      savePushSubscription(subscription).catch((error) =>
        console.error('[알림 구독 다시 저장 실패]', error),
      )
    }
    return 'on'
  } catch {
    return 'off'
  }
}

// 구독할 때 쓴 공개 키가 지금 서버 키와 같은지 (브라우저가 키를 안 알려 주면 같다고 본다)
function sameKey(subscription, serverKey) {
  const used = subscription.options?.applicationServerKey
  if (!used) return true
  const bytes = new Uint8Array(used)
  return bytes.length === serverKey.length && bytes.every((b, i) => b === serverKey[i])
}

// 서버 공개 키(base64url) → 브라우저 subscribe()가 받는 바이트
function base64UrlToBytes(value) {
  const padded = value + '='.repeat((4 - (value.length % 4)) % 4)
  const binary = atob(padded.replace(/-/g, '+').replace(/_/g, '/'))
  return Uint8Array.from(binary, (c) => c.charCodeAt(0))
}
