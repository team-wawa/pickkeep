import { useRef, useState } from 'react'
import { analyzeScreenshot } from '../api/analyze'

export const MAX_FILES = 20

// 동시에 분석할 최대 장수. 분석 시간 대부분이 AI 서버 대기라 여러 장을 겹쳐 보내면 빨라진다.
// 너무 많이 보내면 Gemini 무료 등급의 분당 요청 수 제한(429)에 걸리므로 3장까지만
export const MAX_CONCURRENT = 3

// 캡처 여러 장을 최대 MAX_CONCURRENT장씩 동시에 분석한다 (US-01)
// 화면을 옮겨도 목록과 진행이 이어지도록 UploadsProvider(App 맨 위)에서 한 번만 쓴다.
// 화면에서는 hooks/uploadsContext.js 의 useUploads()로 꺼내 쓴다.
// retry(id): 실패한 사진 다시 분석, markManualSaved(id, 결과): 직접 입력으로 저장한 사진을 완료로 바꿈
// items: [{ id, file, preview, status: waiting|analyzing|done|failed, startedAt, title, actionCount, captureId, error }]
// startedAt: 분석을 시작한 시각(ms). 분석 중일 때 지난 시간을 보여 주는 데 쓴다
export function useBatchAnalyze() {
  const [items, setItems] = useState([])
  const nextId = useRef(0)
  const queue = useRef([]) // 아직 분석 안 한 사진
  const active = useRef(0) // 지금 서버로 보내 분석 중인 장수

  function update(id, changes) {
    setItems((list) => list.map((it) => (it.id === id ? { ...it, ...changes } : it)))
  }

  // 대기 중인 사진을 빈자리만큼 서버로 보낸다. 한 장이 끝나면 다시 불러 다음 사진을 채운다.
  // 여러 번 골라도 동시에 MAX_CONCURRENT장을 넘지 않는다
  function run() {
    while (active.current < MAX_CONCURRENT && queue.current.length > 0) {
      const it = queue.current.shift()
      active.current += 1
      analyzeOne(it).finally(() => {
        active.current -= 1
        run()
      })
    }
  }

  async function analyzeOne(it) {
    update(it.id, { status: 'analyzing', startedAt: Date.now() })
    try {
      const result = await analyzeScreenshot(it.file)
      update(it.id, {
        status: 'done',
        title: result.source?.title || '제목 없음',
        actionCount: result.actions?.length ?? 0,
        captureId: result.capture_id ?? null,
      })
    } catch (e) {
      update(it.id, { status: 'failed', error: e.message })
    }
  }

  // 사진을 목록에 넣고 분석 시작. 한 번에 MAX_FILES장까지만 받고, 넘친 장수를 돌려준다
  function addFiles(fileList) {
    const all = [...fileList]
    const added = all.slice(0, MAX_FILES).map((file) => ({
      id: nextId.current++,
      file,
      preview: URL.createObjectURL(file),
      status: 'waiting',
      name: file.name,
    }))
    setItems((list) => [...added, ...list])
    queue.current.push(...added)
    run()
    return all.length - added.length
  }

  // 실패한 사진을 다시 분석한다. 대기 줄 맨 뒤에 넣는다
  function retry(id) {
    const it = items.find((x) => x.id === id)
    if (!it || it.status !== 'failed') return
    update(id, { status: 'waiting', error: undefined })
    queue.current.push(it)
    run()
  }

  // 직접 입력으로 저장했으면 그 사진은 실패가 아니라 완료로 바꾼다
  function markManualSaved(id, { title, actionCount, captureId }) {
    update(id, {
      status: 'done',
      title,
      actionCount,
      captureId: captureId ?? null,
      error: undefined,
    })
  }

  return { items, addFiles, retry, markManualSaved }
}
