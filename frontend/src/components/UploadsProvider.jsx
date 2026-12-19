import { useBatchAnalyze } from '../hooks/useBatchAnalyze'
import { UploadsContext } from '../hooks/uploadsContext'

// + 탭 업로드 목록을 앱 전체에 한 개만 둔다.
// 결과를 열어 원본 상세로 가거나 다른 탭에 갔다 와도 목록과 분석 진행이 그대로 남는다
export default function UploadsProvider({ children }) {
  const uploads = useBatchAnalyze()
  return <UploadsContext.Provider value={uploads}>{children}</UploadsContext.Provider>
}
