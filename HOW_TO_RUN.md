# 실행 방법

백엔드와 프론트엔드를 **터미널 2개**에서 각각 실행합니다.

## 백엔드 (FastAPI)

```bash
cd backend

# 가상환경 만들기 (처음 한 번)
python -m venv .venv

# 가상환경 켜기
# Windows
.venv\Scripts\activate
# Mac
source .venv/bin/activate

# 패키지 설치 (처음 한 번, requirements.txt 바뀌면 다시)
pip install -r requirements.txt

# .env 만들기 (처음 한 번)
# .env.example 을 복사해서 이름을 .env 로 바꾸고 GEMINI_API_KEY 를 넣습니다.
# 키를 비워두면 AI 대신 예시 데이터가 나옵니다.

# 서버 실행
uvicorn app.main:app --reload
```

- http://localhost:8000/health → `{"status":"ok"}` 가 보이면 성공
- http://localhost:8000/docs → API 문서. 여기서 이미지(`file`)를 올리거나 글(`text`)을 넣어 `/analyze` 를 바로 테스트할 수 있습니다. 둘 중 하나만 보냅니다.
  - 단, `.env`에 Supabase 키가 있으면 로그인 토큰이 필요해서 `/docs`에서는 401이 납니다. 이때는 프론트 화면에서 테스트하세요.

### 테스트

AI와 Supabase를 부르지 않고 가짜 연결로 후처리·로그인 확인·행동 조회 코드를 확인합니다. (가상환경을 켠 상태에서)

```bash
cd backend
python -m unittest discover -s tests
```

## 프론트엔드 (React + Vite)

```bash
cd frontend

# 패키지 설치 (처음 한 번, package.json 바뀌면 다시)
npm install

# .env 만들기 (처음 한 번): .env.example 을 복사해서 .env 로 이름 변경

# 실행
npm run dev
```

- http://localhost:5173 접속 → 스크린샷 선택 → 분석하기

## 익명 로그인 (Supabase)

회원가입 없이 기기마다 익명 사용자를 하나 만들어, 내 캡처·행동만 보이게 구분합니다.

```
프론트: 앱이 켜지면 Supabase 익명 로그인 → 토큰을 Authorization 헤더로 백엔드에 보냄 (src/api/client.js)
백엔드: 토큰으로 사용자 확인 (app/auth.py) → user_id 를 붙여 저장
```

### 처음 한 번 설정

1. Supabase 대시보드 → **Authentication → Sign In / Providers** → **Anonymous sign-ins** 켜기 (프로젝트에 한 번만)
2. Supabase 대시보드 → **Project Settings → API Keys** 에서 키 복사
3. `.env` 두 개에 값 넣기

| 파일 | 칸 | 넣는 값 |
|---|---|---|
| `backend/.env` | `SUPABASE_URL` | Project URL |
| `backend/.env` | `SUPABASE_SECRET_KEY` | **secret** 키 (`sb_secret_...` 또는 service_role) |
| `frontend/.env` | `VITE_SUPABASE_URL` | Project URL (위와 같은 값) |
| `frontend/.env` | `VITE_SUPABASE_PUBLISHABLE_KEY` | **publishable** 키 (`sb_publishable_...` 또는 anon) |

> ⚠️ secret 키는 `backend/.env`에만 넣습니다. 프론트 코드는 브라우저로 그대로 전달되므로 `frontend/.env`에는 공개용 키만 넣습니다.

### 키 없이 개발할 때

`.env`에 Supabase 값을 비워 두면 로그인 확인을 건너뛰고, 저장도 하지 않습니다. 화면만 만들 때는 이대로 쓰면 됩니다.

### 새 API를 부를 때 (프론트)

`fetch`를 직접 쓰지 말고 `src/api/client.js`의 `apiFetch`를 씁니다. 로그인 토큰과 에러 메시지 처리를 자동으로 해 줍니다.

```js
import { apiFetch } from './client'

export function getActions(from, to) {
  return apiFetch(`/actions?from=${from}&to=${to}`)
}
```

## 알림 (웹 푸시·이메일)

행동의 `notify_at`(DB 트리거가 계산)이 지나면 `pg_cron`이 1분마다 `POST /reminders/send`를 불러 알림을 보냅니다. 웹 푸시를 받을 기기가 없으면 이메일로 보냅니다. 보낼 시각이 하루 넘게 지난 알림은 보내지 않습니다.

### 처음 한 번 설정 (백엔드)

1. **VAPID 키 만들기** (팀에서 한 번만, 키를 바꾸면 기존 구독이 모두 끊김)
   ```bash
   cd backend
   python scripts/make_vapid_keys.py
   ```
   출력된 두 줄을 `backend/.env`와 Render 환경변수에 넣고, `VAPID_SUBJECT=mailto:팀메일`도 채웁니다.
2. **`REMINDER_SECRET`** 에 긴 랜덤 문자열을 넣습니다 (`.env`와 Render 둘 다).
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`
3. (선택) 이메일 알림: `SMTP_HOST`·`SMTP_PORT`·`SMTP_USER`·`SMTP_PASSWORD`·`SMTP_FROM`. 비우면 이메일은 보내지 않습니다.
4. **pg_cron 등록**: `docs/migrations/2026-12-18_notify_at_null_lead_time.sql`(알림 시점이 없으면 알림 안 보냄)을 먼저 실행해 둡니다. 그다음 백엔드를 배포한 뒤 `docs/migrations/2026-12-18_reminder_cron.sql`을 Supabase SQL Editor에서 실행합니다.
   파일 안 1번(Vault에 주소·비밀 값 저장)은 실제 값으로 바꿔서 따로 실행하고, 값은 커밋하지 않습니다.

### 프론트에서 구독하기

| API | 설명 |
|---|---|
| `GET /push-subscriptions/public-key` | `{ "public_key": "..." }`. `pushManager.subscribe({ applicationServerKey })`에 넣는 값 (로그인 필요 없음) |
| `POST /push-subscriptions` | 로그인 토큰. 본문은 `subscription.toJSON()` 그대로 (`{ endpoint, keys: { p256dh, auth } }`). 이메일도 받으려면 `email` 추가, 이메일만이면 `{ "email": "..." }` |
| `DELETE /push-subscriptions` | 로그인 토큰. `{ "endpoint": "..." }` → 알림 끄기 |

서비스워커가 받는 푸시 내용(JSON):

```json
{ "title": "📝 MT 신청하기", "body": "12월 20일(일) 18:00 · 하루 전 알림", "url": "https://배포주소/captures/<원본 id>", "action_id": "<행동 id>" }
```

`title`·`body`로 알림을 띄우고, 알림을 누르면 `url`을 엽니다. (아이폰은 홈 화면에 추가한 뒤에만 웹 푸시를 받습니다)

### 손으로 발송해 보기 (로컬)

```bash
curl -X POST http://localhost:8000/reminders/send -H "X-Reminder-Secret: <REMINDER_SECRET>"
```

응답 `{"due": 보낼 행동 수, "pushed": 푸시 성공, "emailed": 이메일 성공, "undelivered": 받을 곳 없음, "expired_subscriptions": 지운 만료 구독}`

### 관련 파일 (backend)

- `app/routers/push.py`: 구독 API, `app/routers/reminders.py`: 발송 API (비밀 값 확인)
- `app/services/reminders.py`: 발송 흐름, `app/services/notifier.py`: 알림 문구·웹 푸시·이메일, `app/services/push_store.py`: 구독·보낼 행동 DB
- `scripts/make_vapid_keys.py`: VAPID 키 만들기
- 테스트: `tests/test_push_api.py`, `test_push_store.py`, `test_reminders.py`, `test_notifier.py`

## 근처 맛집·카페 검색 (카카오 로컬 API, 선택)

약속 상세의 "근처에서 새로 찾기"가 그 동네 맛집·카페를 앱 안에 보여 줍니다 (`GET /places/nearby`, PRD 12.5).
키가 없어도 서버와 화면은 그대로 동작합니다. 이때는 목록 대신 카카오맵 검색 링크만 보입니다.

1. [카카오 디벨로퍼스](https://developers.kakao.com)에서 앱을 만듭니다.
2. 앱 관리 페이지의 **[카카오맵] > [사용 설정]** 상태를 **ON**으로 바꿉니다. (안 켜면 검색이 실패합니다)
   - 무료 쿼터는 **개발자 계정에서 처음으로 카카오맵을 켠 앱 하나**에만 붙습니다. 이미 다른 앱에서 켠 적이 있는 계정은 피합니다.
3. 앱 키의 **REST API 키**를 `backend/.env`와 Render 환경변수에 `KAKAO_REST_API_KEY`로 넣습니다. (JavaScript 키가 아닙니다. 프론트에는 넣지 않습니다)
4. 서버를 다시 켜고 약속 상세를 열어, "근처에서 새로 찾기" 아래에 가게 목록이 나오는지 봅니다.
   - 목록 대신 링크만 보이면 서버 로그의 `[장소 검색 오류]` 줄을 확인합니다.

관련 파일: `backend/app/services/place_search.py`, `backend/app/routers/places.py`, `frontend/src/components/NearbySearch.jsx`

## 폴더 구조

```
backend/
├── app/
│   ├── main.py            서버 시작점, /health
│   ├── config.py          .env 설정 읽기
│   ├── auth.py            로그인 토큰으로 사용자 확인
│   ├── prompts.py         AI 지시문 (docs/ai-output-format.md 와 같이 수정)
│   ├── schemas.py         AI 응답 JSON 모양 (prompts.py 와 같이 수정)
│   ├── request_schemas.py 행동·원본 수정 요청 모양 (PATCH·POST 에서 받는 칸)
│   ├── routers/
│   │   ├── analyze.py     POST /analyze
│   │   ├── actions.py     GET /actions (기간별 행동 목록, PRD 12.1), PATCH·DELETE /actions/{id}
│   │   ├── captures.py    GET·PATCH·DELETE /captures/{id}, POST /captures/{id}/actions
│   │   ├── shares.py      POST·GET /captures/{id}/share (공유 링크 만들기·현황판, PRD 12.2), GET /shares (12.4)
│   │   ├── share_public.py  GET /share/{token}, POST /share/{token}/check (로그인 없이, PRD 12.3)
│   │   ├── places.py      GET /places (저장 장소), GET /places/nearby (근처 맛집·카페, PRD 12.5)
│   │   ├── appointments.py  POST /appointments (약속 등록)
│   │   ├── manual.py      POST /captures/manual (분석 실패 캡처 직접 입력)
│   │   └── common.py      라우터 공용 (DB 설정 확인, DB 오류 → 500)
│   └── services/
│       ├── ai.py          AI 호출 + 후처리 (기본값, 날짜·계좌번호 검사, 재시도)
│       ├── db.py          Supabase 저장·조회
│       ├── action_response.py  행동·원본 응답 모양 (프론트 toAction()·toActionDetail()·toCapture() 와 맞춤)
│       ├── action_defaults.py  행동 추가·수정 때 비어 있는 알림 시점 기본값 채우기
│       ├── capture_store.py    원본·행동 1건 조회·수정·삭제, 원본 이미지 주소
│       ├── share_store.py      공유 링크 저장·조회, 완료 체크 목록
│       ├── share_token.py      공유 링크 토큰·주소 만들기
│       ├── share_response.py   공유 페이지 응답 모양 (숨길 항목 빼기, 계좌번호·링크 거르기)
│       ├── my_shares_response.py  공유 중인 공지 목록 응답 모양 (다음 기한·완료 인원)
│       ├── manual_store.py     저장 장소 조회, 직접 등록한 원본·행동 저장
│       ├── manual_rows.py      약속·직접 입력 → DB 행 (manual, 알림 기본값)
│       ├── place_search.py     근처 맛집·카페 검색 (카카오 로컬 API)
│       ├── date_range.py  기간 조회 from~to 읽기·검사
│       ├── supabase_client.py  Supabase 연결 (저장·로그인 확인이 같이 씀)
│       └── mock.py        키 없을 때 쓰는 예시 데이터
├── tests/
│   ├── test_postprocess.py    후처리 테스트
│   ├── test_auth.py           로그인 토큰 확인 테스트
│   ├── test_date_range.py     기간 읽기·검사 테스트
│   ├── test_actions_query.py  행동 조회·응답 모양 테스트
│   ├── test_actions_api.py    GET /actions 테스트
│   ├── test_capture_store.py  원본·행동 조회·수정·삭제 조건 테스트
│   ├── test_capture_action_api.py  원본·행동 API 테스트
│   ├── test_share_token.py    공유 링크 토큰·주소 테스트
│   ├── test_share_store.py    공유 링크 DB 조건 테스트
│   ├── test_share_api.py      공유 링크 만들기·현황판 API 테스트
│   ├── test_share_response.py 공유 페이지 응답 모양 테스트
│   ├── test_share_public_api.py  공유 열람·완료 체크 API 테스트
│   ├── test_my_shares_response.py  공유 중인 공지 목록 응답 모양 테스트
│   ├── test_my_shares_api.py  GET /shares API 테스트
│   ├── test_manual_store.py   저장 장소·직접 저장 DB 함수 테스트
│   ├── test_manual_rows.py    약속·직접 입력 행 만들기 테스트
│   └── test_manual_api.py     장소·약속·직접 입력 API 테스트
└── requirements.txt

frontend/
├── public/
│   └── sw.js         서비스 워커: 웹 푸시를 받아 알림 띄우기, 누르면 원본 상세 열기
└── src/
    ├── api/          서버 호출 (나중에 앱으로 옮길 때 그대로 복사)
    │   ├── client.js     공용 호출 함수 apiFetch (로그인 토큰 자동 첨부)
    │   ├── auth.js       익명 로그인
    │   ├── push.js       알림 구독 (웹 푸시·이메일)
    │   └── supabase.js   Supabase 연결 (로그인에만 사용)
    ├── hooks/        데이터 불러오기·상태 관리
    ├── utils/        날짜 계산 등
    ├── components/   화면 (앱으로 옮기면 여기만 다시 만듦)
    └── App.jsx
```
