import { NavLink } from 'react-router-dom'
import { paths } from '../routes'

// 하단 탭 바: 홈 / 캘린더 / + / 저장 장소 / 쿠폰
// 지금 보고 있는 탭은 NavLink가 className에 'active'를 붙여 준다.
const tabs = [
  { to: paths.home, label: '홈', end: true },
  { to: paths.calendar, label: '캘린더' },
  { to: paths.add, label: '+', ariaLabel: '추가하기', plus: true },
  { to: paths.places, label: '저장 장소' },
  { to: paths.coupons, label: '쿠폰' },
]

export default function TabBar() {
  return (
    <nav className="tab-bar">
      {tabs.map((tab) => (
        <NavLink key={tab.to} to={tab.to} end={tab.end} aria-label={tab.ariaLabel}>
          {tab.plus ? <span className="tab-plus">{tab.label}</span> : tab.label}
        </NavLink>
      ))}
    </nav>
  )
}
