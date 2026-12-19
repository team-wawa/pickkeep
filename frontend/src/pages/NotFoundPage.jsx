import { Link, useLocation, useNavigate } from 'react-router-dom'
import { paths } from '../routes'
import './NotFoundPage.css'

// 없는 주소로 들어왔을 때 보이는 화면 (하단 탭 없음)
// - 안내 문구와 [홈으로] 버튼으로 홈에 돌아갈 수 있게 한다
// - 앱 안에서 이동해 온 경우에만 [뒤로] 버튼을 보여 준다 (링크로 바로 들어온 경우는 돌아갈 곳이 없음)
export default function NotFoundPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const canGoBack = location.key !== 'default'

  return (
    <main className="app notfound-page">
      <h1 className="notfound-title">화면을 찾을 수 없어요</h1>
      <p className="notfound-desc">
        주소가 잘못됐거나 없어진 화면이에요.
        <br />
        홈에서 다시 찾아 주세요.
      </p>

      <div className="notfound-actions">
        <Link className="btn btn-primary" to={paths.home} replace>
          홈으로
        </Link>
        {canGoBack && (
          <button type="button" className="btn btn-ghost" onClick={() => navigate(-1)}>
            뒤로
          </button>
        )}
      </div>
    </main>
  )
}
