// 약속 등록 관련 서버 호출.
// 서버 응답 모양이 바뀌면 이 파일만 고치면 된다.
// 저장 장소 목록은 api/places.js의 getPlaces()를 쓴다 (같은 요청을 한 곳에서만 관리)
import { apiFetch } from './client'

// 약속 1건 등록. date: 'YYYY-MM-DD', time: 'HH:MM' 또는 '' (비우면 종일)
export async function createAppointment({ title, date, time, areaTag }) {
  const allDay = !time
  const datetime = new Date(`${date}T${time || '00:00'}`).toISOString()
  return apiFetch('/appointments', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, datetime, all_day: allDay, area_tag: areaTag }),
  })
}
