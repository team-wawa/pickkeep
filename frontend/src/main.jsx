import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App.jsx'
import { ensureSignedIn } from './api/auth'
import { registerServiceWorker } from './hooks/usePushNotifications'
import './index.css'

// 앱이 켜지면 바로 익명 로그인해 둔다. 실패해도 화면은 띄우고, 서버 요청 때 다시 시도한다.
ensureSignedIn().catch((error) => console.error('[익명 로그인 실패]', error))

// 웹 푸시를 받을 서비스 워커 (frontend/public/sw.js)
registerServiceWorker()

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
)
