-- 2026-12-18 lead_time_minutes 가 null 이면 알림 없음 (#82 리뷰)
-- 이미 만들어진 Supabase DB에 적용하는 변경 SQL입니다.
-- Supabase SQL Editor > New query 에 이 파일 내용만 붙여넣고 Run
-- or replace 를 붙여서 여러 번 실행해도 에러가 나지 않습니다.
--
-- 왜: 2026-12-17_notify_at_trigger.sql 의 compute_notify_at 은 coalesce(lead_time_minutes, 0) 으로 계산해서
--     null 이 "일정 시각 정각에 알림"이 됐다. 백엔드(fill_lead_time)는 null 을 "알림 없음"으로 쓴다.

-- 1. 알림 시각 계산: lead_time_minutes 가 null 이면 null (알림 없음)
--    종일 일정은 그날 09:00(한국 시간)을 기준으로 뺀다. 날짜가 없으면(visit 등) 알림 없음
create or replace function compute_notify_at(
  p_datetime timestamptz,
  p_all_day boolean,
  p_lead_time_minutes integer
) returns timestamptz
language sql stable
as $$
  select case
    when p_datetime is null then null
    when p_lead_time_minutes is null then null
    when p_all_day then
      (((p_datetime at time zone 'Asia/Seoul')::date + time '09:00') at time zone 'Asia/Seoul')
        - make_interval(mins => p_lead_time_minutes)
    else
      p_datetime - make_interval(mins => p_lead_time_minutes)
  end
$$;

-- 2. 이미 저장된 행동 중 lead_time_minutes 가 null 인데 notify_at 이 채워진 것 비우기 (아직 안 보낸 것만)
--    (위 함수는 앞으로 저장·수정하는 행동에만 적용되므로)
update actions
set notify_at = null
where lead_time_minutes is null
  and notify_at is not null
  and notified_at is null;
