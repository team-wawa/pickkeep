// 서비스 워커: 서버가 보낸 웹 푸시를 받아 알림으로 띄우고, 알림을 누르면 원본 상세를 연다 (US-09)
// 푸시 내용 (백엔드 app/services/notifier.py build_message):
// { "title": "📝 MT 신청하기", "body": "12월 20일(일) 18:00 · 하루 전 알림", "url": "https://.../captures/<id>", "action_id": "<id>" }
// 이 파일은 빌드를 거치지 않고 그대로 /sw.js 로 나간다 (frontend/public).

self.addEventListener('install', () => {
  // 새 버전이 오면 기다리지 않고 바로 바꾼다
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim())
})

self.addEventListener('push', (event) => {
  let data = {}
  try {
    data = event.data ? event.data.json() : {}
  } catch {
    data = { body: event.data ? event.data.text() : '' }
  }

  const title = data.title || '챙길 일이 있어요'
  event.waitUntil(
    self.registration.showNotification(title, {
      body: data.body || '',
      // 같은 행동 알림이 두 번 오면 하나로 합친다
      tag: data.action_id || undefined,
      data: { url: data.url || '/' },
    }),
  )
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const url = new URL(event.notification.data?.url || '/', self.location.origin).href

  event.waitUntil(
    (async () => {
      // 앱이 이미 열려 있으면 그 창에서 열고, 없으면 새 창
      const windows = await self.clients.matchAll({ type: 'window', includeUncontrolled: true })
      const same = windows.find((w) => new URL(w.url).origin === new URL(url).origin)
      if (same) {
        await same.focus()
        // 서비스 워커가 관리하지 않는 창이면 navigate 가 실패한다 → 새 창으로 연다
        return same.navigate(url).catch(() => self.clients.openWindow(url))
      }
      return self.clients.openWindow(url)
    })(),
  )
})
