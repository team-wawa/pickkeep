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
│   │   ├── places.py      GET /places (저장 장소, PRD 12.5)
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
└── src/
    ├── api/          서버 호출 (나중에 앱으로 옮길 때 그대로 복사)
    │   ├── client.js     공용 호출 함수 apiFetch (로그인 토큰 자동 첨부)
    │   ├── auth.js       익명 로그인
    │   └── supabase.js   Supabase 연결 (로그인에만 사용)
    ├── hooks/        데이터 불러오기·상태 관리
    ├── utils/        날짜 계산 등
    ├── components/   화면 (앱으로 옮기면 여기만 다시 만듦)
    └── App.jsx
```
