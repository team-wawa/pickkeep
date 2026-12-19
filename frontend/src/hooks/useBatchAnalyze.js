import { useRef, useState } from 'react'
import { analyzeScreenshot } from '../api/analyze'

const MAX_FILES = 20

// 캡처 여러 장을 한 장씩 차례로 분석한다 (US-01)
// items: [{ id, file, preview, status: waiting|analyzing|done|failed, title, actionCount, captureId, error }]
export function useBatchAnalyze() {
  const [items, setItems] = useState([])
  const nextId = useRef(0)
  const queue = useRef([]) // 아직 분석 안 한 사진
  const running = useRef(false)

  function update(id, changes) {
    setItems((list) => list.map((it) => (it.id === id ? { ...it, ...changes } : it)))
  }

  // 대기 중인 사진을 한 장씩 서버로. 여러 번 골라도 동시에 두 장씩 보내지 않는다
  async function run() {
    if (running.current) return
    running.current = true
    while (queue.current.length > 0) {
      const it = queue.current.shift()
      update(it.id, { status: 'analyzing' })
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
    running.current = false
  }

  function addFiles(fileList) {
    const files = [...fileList].slice(0, MAX_FILES)
    const added = files.map((file) => ({
      id: nextId.current++,
      file,
      preview: URL.createObjectURL(file),
      status: 'waiting',
      name: file.name,
    }))
    setItems((list) => [...added, ...list])
    queue.current.push(...added)
    run()
  }

  return { items, addFiles, maxFiles: MAX_FILES }
}
