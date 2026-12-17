-- Supabase 테이블 생성 SQL (전체 설계도)
-- 처음 DB를 만들 때만 SQL Editor > New query 에 붙여넣고 Run 합니다.
-- 이미 만들어진 DB에는 이 파일을 다시 실행하지 말고, docs/migrations/ 의 변경 SQL만 실행합니다.
-- 구조를 바꾸면 이 파일과 docs/migrations/ 변경 SQL을 같이 커밋합니다.

-- 캡처 원본 1장
create table captures (
  id uuid primary key default gen_random_uuid(),
  user_id uuid,                          -- 올린 사람 (Supabase 익명 로그인 사용자 id)
  input_type text not null default 'image', -- image(캡처) / text(붙여넣은 글) / manual(직접 등록한 약속)
  image_path text,                       -- Storage에 저장한 이미지 경로 (input_type이 image일 때)
  raw_text text,                         -- 붙여넣은 원문 (input_type이 text일 때)
  category text,                         -- notice, chat, gifticon, ticket, place, other
  title text,
  summary text,
  organizer text,
  area_tag text,                         -- 동네 이름 (예: 성수). place 캡처 등
  warnings jsonb not null default '[]',
  ai_raw jsonb,                          -- AI가 처음 돌려준 응답 그대로 (디버깅·정확도 평가용)
  created_at timestamptz not null default now()
);

-- 캡처에서 뽑은 행동 여러 개
create table actions (
  id uuid primary key default gen_random_uuid(),
  capture_id uuid not null references captures(id) on delete cascade,
  user_id uuid,                          -- 소유자. captures.user_id와 같은 값 (조회·본인 확인을 단순하게)
  action_type text not null,             -- submission, payment, refund, ticketing, event, appointment, expiry, visit, other
  title text not null,
  datetime timestamptz,                  -- 날짜 없으면 null
  all_day boolean not null default false,
  location text,
  evidence text,
  confidence text,                       -- high, medium, low
  lead_time_minutes integer,
  lead_time_reason text,
  quick_actions jsonb not null default '[]',
  requirements jsonb not null default '[]',
  status text not null default 'todo',  -- todo(할 일) / done(완료). done이면 알림 안 보냄
  notify_at timestamptz,                 -- 알림 보낼 시각 = datetime − lead_time_minutes (날짜 없으면 null)
  notified_at timestamptz,               -- 알림 보낸 시각 (null이면 아직 안 보냄)
  edited_by_user boolean not null default false, -- 사용자가 직접 수정했는지
  capacity integer,                      -- 참여 대상 인원 (공유하는 사람이 입력, 없으면 null)
  created_at timestamptz not null default now()
);

-- 내 행동을 기간으로 조회 (홈 대시보드·캘린더·구독 피드가 모두 이 조건으로 조회)
create index actions_user_datetime_idx on actions (user_id, datetime);

-- 알림 보낼 행동 찾기 (1분마다 "보낼 시각이 지났고(하루 안), 아직 안 보냈고, 미완료"인 것만)
create index actions_notify_idx on actions (notify_at)
  where notified_at is null and status = 'todo';

-- 내가 올린 캡처 목록
create index captures_user_idx on captures (user_id, created_at);

-- 공유 링크: 공지(캡처) 1개당 링크 1개
create table shares (
  id uuid primary key default gen_random_uuid(),
  capture_id uuid not null unique references captures(id) on delete cascade, -- 다시 만들면 같은 줄을 고침
  user_id uuid,                          -- 공유한 사람 ("공유 중인 공지" 목록 조회용)
  token text not null unique,            -- 링크에 들어가는 랜덤 값 (백엔드에서 secrets.token_urlsafe로 만듦)
  include_fields jsonb not null default '{}', -- 공유할 항목. 예: {"account": true} 면 계좌번호 포함
  expires_at timestamptz,                -- 이 시각이 지나면 링크 만료 (null이면 만료 없음)
  created_at timestamptz not null default now()
);

create index shares_user_idx on shares (user_id, created_at);

-- 공유받은 사람의 완료 체크: 닉네임 + 행동마다 1줄
create table share_checks (
  id uuid primary key default gen_random_uuid(),
  share_id uuid not null references shares(id) on delete cascade,
  action_id uuid not null references actions(id) on delete cascade,
  nickname text not null,
  done boolean not null default true,    -- 체크를 풀면 false
  updated_at timestamptz not null default now(),
  unique (share_id, action_id, nickname) -- 같은 사람이 다시 누르면 같은 줄을 고침
);

-- 웹 푸시 구독: 기기(브라우저)마다 1줄. 푸시를 못 받으면 email만 있는 줄도 가능
create table push_subscriptions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  endpoint text unique,                  -- 브라우저가 준 푸시 주소
  keys jsonb,                            -- {"p256dh": "...", "auth": "..."}
  email text,                            -- 이메일 알림용 (선택)
  created_at timestamptz not null default now(),
  check (endpoint is not null or email is not null)
);

create index push_subscriptions_user_idx on push_subscriptions (user_id);

-- 알림 시각 계산: datetime − lead_time_minutes
-- 종일 일정은 그날 09:00(한국 시간)을 기준으로 뺀다.
-- 날짜가 없거나 lead_time_minutes 가 null 이면 알림 없음 (백엔드 fill_lead_time 과 같은 뜻)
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

-- 행동을 저장·수정할 때 자동으로
-- - user_id가 비어 있으면 캡처 주인을 채운다
-- - notify_at을 다시 계산하고, 알림 시각이 바뀌었으면 notified_at을 비워서 새로 보내게 한다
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

create trigger actions_before_write
  before insert or update on actions
  for each row execute function actions_before_write();

-- 보안: 백엔드 비밀 키 말고는 읽고 쓰지 못하게 잠그기
alter table captures enable row level security;
alter table actions enable row level security;
alter table shares enable row level security;
alter table share_checks enable row level security;
alter table push_subscriptions enable row level security;