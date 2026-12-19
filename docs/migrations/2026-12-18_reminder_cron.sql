-- 2026-12-18 알림 발송 API를 1분마다 부르기 (pg_cron + pg_net)
-- Supabase SQL Editor > New query 에 붙여넣고 Run. 여러 번 실행해도 됩니다 (같은 이름의 작업을 덮어씀).
--
-- 준비
--   - 백엔드가 배포되어 있어야 합니다 (Supabase 가 localhost 는 부를 수 없음)
--   - Render 환경변수에 REMINDER_SECRET 을 넣어 두세요
--   - 아래 1번의 두 줄은 실제 값으로 바꿔서 "따로" 한 번만 실행하세요. 실제 값은 이 파일에 적어 커밋하지 않습니다

-- 0. 확장 켜기 (Database > Extensions 에서 켜도 같음)
create extension if not exists pg_cron;
create extension if not exists pg_net;

-- 1. 부를 주소와 비밀 값을 Vault 에 저장 (주석을 풀고 값을 바꿔서 따로 실행)
-- select vault.create_secret('https://<백엔드 주소>/reminders/send', 'reminder_url');
-- select vault.create_secret('<REMINDER_SECRET 과 같은 값>', 'reminder_secret');
--   값을 바꿀 때: select vault.update_secret((select id from vault.secrets where name = 'reminder_url'), '<새 값>');

-- 2. 1분마다 POST /reminders/send 호출
--    Render 무료 서버는 쉬다가 깨어나는 데 수십 초 걸릴 수 있어 기다리는 시간을 60초로 둔다
select cron.schedule(
  'send-reminders',
  '* * * * *',
  $$
  select net.http_post(
    url := (select decrypted_secret from vault.decrypted_secrets where name = 'reminder_url'),
    headers := jsonb_build_object(
      'Content-Type', 'application/json',
      'X-Reminder-Secret', (select decrypted_secret from vault.decrypted_secrets where name = 'reminder_secret')
    ),
    body := '{}'::jsonb,
    timeout_milliseconds := 60000
  );
  $$
);

-- 확인
--   등록된 작업:   select jobid, jobname, schedule, active from cron.job;
--   실행 기록:     select status, return_message, start_time from cron.job_run_details order by start_time desc limit 5;
--   서버 응답:     select status_code, content, created from net._http_response order by created desc limit 5;
--                  (200 이고 content 에 {"due": .., "pushed": ..} 가 보이면 성공. 401 이면 비밀 값이 서로 다름)
-- 끄기
--   select cron.unschedule('send-reminders');
