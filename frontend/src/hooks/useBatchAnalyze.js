import { useRef, useState } from 'react'
import { analyzeScreenshot } from '../api/analyze'

const MAX_FILES = 20

// 캡처 여러 장을 한 장씩 차례로 분석한다 (US-01)
// items: [{ id, file, preview, status: waiting|analyzing|done|failed, title, actionCount, captureId, error }]
export function useBatchAnalyze() {
  const [items, setItems] = useState([])
  const nextId = useRef(0)

  function update(id, changes) {
    setItems((list) => list.map((it) => (it.id === id ? { ...it, ...changes } : it)))
  }

  async function addFiles(fileList) {
    const files = [...fileList].slice(0, MAX_FILES)
    const added = files.map((file) => ({
      id: nextId.current++,
      file,
      preview: URL.createObjectURL(file),
      status: 'waiting',
      name: file.name,
    }))
    setItems((list) => [...added, ...list])

    // 서버에 한꺼번에 보내지 않고 한 장씩
    for (const it of added) {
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
  }

  return { items, addFiles, maxFiles: MAX_FILES }
}
