// 직접 입력(분석 실패한 캡처) 저장 서버 호출.
// 서버 응답 모양이 바뀌면 이 파일만 고치면 된다. 요청·응답 모양: PRD 12장 POST /captures/manual
import { apiFetch } from './client'

// 원본 1개 + 행동 여러 개를 한 번에 저장한다.
// todos: [{ title, actionType, date: 'YYYY-MM-DD', time: 'HH:MM' | '', allDay }]
export async function saveManualCapture({ imagePath, category, title, description, todos }) {
  return apiFetch('/captures/manual', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      image_path: imagePath ?? null,
      category,
      title,
      description,
      actions: todos.map((t) => ({
        title: t.title,
        action_type: t.actionType,
        datetime: t.date
          ? new Date(`${t.date}T${t.allDay || !t.time ? '00:00' : t.time}`).toISOString()
          : null,
        all_day: t.allDay || !t.time,
      })),
    }),
  })
}
