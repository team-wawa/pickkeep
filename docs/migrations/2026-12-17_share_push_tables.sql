-- 2026-12-17 공유·웹 푸시 테이블 추가 (#74)
-- 이미 만들어진 Supabase DB에 적용하는 변경 SQL입니다.
-- Supabase SQL Editor > New query 에 이 파일 내용만 붙여넣고 Run
-- if not exists 를 붙여서 여러 번 실행해도 에러가 나지 않습니다.

-- 1. 공유 링크: 공지(캡처) 1개당 링크 1개
create table if not exists shares (
  id uuid primary key default gen_random_uuid(),
  capture_id uuid not null unique references captures(id) on delete cascade, -- 다시 만들면 같은 줄을 고침
  user_id uuid,                          -- 공유한 사람 ("공유 중인 공지" 목록 조회용)
  token text not null unique,            -- 링크에 들어가는 랜덤 값 (백엔드에서 secrets.token_urlsafe로 만듦)
  include_fields jsonb not null default '{}', -- 공유할 항목. 예: {"account": true} 면 계좌번호 포함
  expires_at timestamptz,                -- 이 시각이 지나면 링크 만료 (null이면 만료 없음)
  created_at timestamptz not null default now()
);

create index if not exists shares_user_idx on shares (user_id, created_at);

-- 2. 공유받은 사람의 완료 체크: 닉네임 + 행동마다 1줄
create table if not exists share_checks (
  id uuid primary key default gen_random_uuid(),
  share_id uuid not null references shares(id) on delete cascade,
  action_id uuid not null references actions(id) on delete cascade,
  nickname text not null,
  done boolean not null default true,    -- 체크를 풀면 false
  updated_at timestamptz not null default now(),
  unique (share_id, action_id, nickname) -- 같은 사람이 다시 누르면 같은 줄을 고침
);

-- 3. 웹 푸시 구독: 기기(브라우저)마다 1줄. 푸시를 못 받으면 email만 있는 줄도 가능
create table if not exists push_subscriptions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  endpoint text unique,                  -- 브라우저가 준 푸시 주소
  keys jsonb,                            -- {"p256dh": "...", "auth": "..."}
  email text,                            -- 이메일 알림용 (선택)
  created_at timestamptz not null default now(),
  check (endpoint is not null or email is not null)
);

create index if not exists push_subscriptions_user_idx on push_subscriptions (user_id);

-- 4. 보안: 백엔드 비밀 키 말고는 읽고 쓰지 못하게 잠그기
alter table shares enable row level security;
alter table share_checks enable row level security;
alter table push_subscriptions enable row level security;
