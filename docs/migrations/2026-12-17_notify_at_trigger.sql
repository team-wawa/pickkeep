-- 2026-12-17 알림 시각(notify_at) 자동 계산 트리거 (#75)
-- 이미 만들어진 Supabase DB에 적용하는 변경 SQL입니다.
-- Supabase SQL Editor > New query 에 이 파일 내용만 붙여넣고 Run
-- or replace / if exists 를 붙여서 여러 번 실행해도 에러가 나지 않습니다.

-- 1. 알림 시각 계산: datetime − lead_time_minutes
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
    when p_all_day then
      (((p_datetime at time zone 'Asia/Seoul')::date + time '09:00') at time zone 'Asia/Seoul')
        - make_interval(mins => coalesce(p_lead_time_minutes, 0))
    else
      p_datetime - make_interval(mins => coalesce(p_lead_time_minutes, 0))
  end
$$;

-- 2. 행동을 저장·수정할 때 자동으로
--    - user_id가 비어 있으면 캡처 주인을 채운다
--    - notify_at을 다시 계산하고, 알림 시각이 바뀌었으면 notified_at을 비워서 새로 보내게 한다
create or replace function actions_before_write()
returns trigger
language plpgsql
as $$
begin
  if new.user_id is null then
    select c.user_id into new.user_id from captures c where c.id = new.capture_id;
  end if;

  new.notify_at := compute_notify_at(new.datetime, new.all_day, new.lead_time_minutes);

  if tg_op = 'UPDATE' and new.notify_at is distinct from old.notify_at then
    new.notified_at := null;
  end if;

  return new;
end
$$;

drop trigger if exists actions_before_write on actions;
create trigger actions_before_write
  before insert or update on actions
  for each row execute function actions_before_write();

-- 3. 이미 저장된 행동의 notify_at 채우기 (아직 안 보낸 것만)
update actions
set notify_at = compute_notify_at(datetime, all_day, lead_time_minutes)
where notified_at is null;
