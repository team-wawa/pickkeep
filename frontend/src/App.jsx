import { Navigate, Route, Routes } from 'react-router-dom'
import TabLayout from './layouts/TabLayout'
import UploadsProvider from './components/UploadsProvider'
import HomePage from './pages/HomePage'
import CalendarPage from './pages/CalendarPage'
import AddPage from './pages/AddPage'
import PlacesPage from './pages/PlacesPage'
import CouponsPage from './pages/CouponsPage'
import ManualEntryPage from './pages/ManualEntryPage'
import CapturePage from './pages/CapturePage'
import ActionNewPage from './pages/ActionNewPage'
import ActionEditPage from './pages/ActionEditPage'
import AccountComparePage from './pages/AccountComparePage'
import ShareSetupPage from './pages/ShareSetupPage'
import ShareViewPage from './pages/ShareViewPage'
import NotFoundPage from './pages/NotFoundPage'
import { paths } from './routes'

// 화면 주소 목록. 주소 이름은 routes.js 와 같게 맞춘다.
// 화면 목록과 이동 흐름: docs/frontend-architecture.md 3·4장
export default function App() {
  return (
    // UploadsProvider: + 탭 업로드 목록을 화면 이동과 상관없이 유지
    <UploadsProvider>
      <Routes>
        {/* 하단 탭 바가 있는 화면 */}
        <Route element={<TabLayout />}>
          <Route index element={<HomePage />} />
          <Route path="calendar" element={<CalendarPage />} />
          <Route path="add" element={<AddPage />} />
          <Route path="places" element={<PlacesPage />} />
          <Route path="coupons" element={<CouponsPage />} />
        </Route>

        {/* 하단 탭 바가 없는 화면 (뒤로 버튼으로 돌아간다) */}
        {/* 예전 약속 등록 주소: 직접 등록 화면을 "약속"이 골라진 채로 연다 */}
        <Route path="add/appointment" element={<Navigate to={paths.appointmentNew()} replace />} />
        <Route path="add/manual" element={<ManualEntryPage />} />
        <Route path="captures/:captureId" element={<CapturePage />} />
        <Route path="captures/:captureId/actions/new" element={<ActionNewPage />} />
        <Route path="actions/:actionId/edit" element={<ActionEditPage />} />
        <Route path="actions/:actionId/compare" element={<AccountComparePage />} />
        <Route path="captures/:captureId/share" element={<ShareSetupPage />} />

        {/* 공유 열람: 로그인 없이 링크로만 여는 화면 */}
        <Route path="s/:token" element={<ShareViewPage />} />

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </UploadsProvider>
  )
}
