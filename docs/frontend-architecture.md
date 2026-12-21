# 프론트엔드 아키텍처

프론트 화면이 **어떤 화면으로 나뉘고, 각 화면이 어떤 데이터를 쓰며, 화면끼리 어떻게 이어지는지**를 정리한 문서입니다.
화면 디자인(색·배치)은 이 문서에 넣지 않고, 화면을 만들 때 `design:` 커밋으로 다듬습니다.

- 화면 모양: 목업 [`docs/design/`](./design/README.md) (목업과 실제 화면이 달라진 곳도 거기 적어 둠)
- 데이터 형식: [`docs/ai-output-format.md`](./ai-output-format.md), [`docs/db-schema.sql`](./db-schema.sql)
- 이 문서를 바꿀 때는 Issue를 만들고 PR로 올립니다.

---

## 1. 기술 스택 (프론트)

| 항목 | 사용 | 비고 |
|---|---|---|
| 기본 | React + Vite, **JavaScript** | PRD 10.1 기술 스택과 기존 코드(#7) 기준 |
| 화면 이동 | React Router (`react-router-dom` v7) | 주소마다 화면 하나 |
| UI 라이브러리 | 사용하지 않음 (직접 제작) | PRD 17장 12/1 결정 항목 |
| 서버 호출 | `fetch` → 백엔드(FastAPI) | DB는 백엔드만 접근 |
| 배포 | Vercel | `frontend/vercel.json`: 어떤 주소로 들어와도 앱이 열리게 설정 |
| 코드 정리 | Prettier (세미콜론 없음, 작은따옴표) | 기존 코드와 같은 형식 |
| PWA·웹 푸시 | `public/manifest.webmanifest`, `public/sw.js` | 홈 화면 설치, 웹 푸시 받기 (US-09) |

## 2. 폴더 구조

```
frontend/
├── vercel.json            배포 시 모든 주소를 앱으로 연결
└── src/
    ├── main.jsx           앱 시작점 (BrowserRouter)
    ├── App.jsx            화면 주소 목록 (어느 주소에 어느 화면)
    ├── routes.js          화면 주소 모음. 주소를 바꿀 때 여기만 고친다
    ├── pages/             화면 하나 = 파일 하나
    ├── layouts/           여러 화면이 같이 쓰는 틀 (하단 탭 바가 붙는 틀)
    ├── components/        화면 부품 (탭 바, 뒤로 버튼, 업로드 칸, 행동 카드 …)
    ├── hooks/             상태 관리 (분석 요청, 뒤로 가기 …)
    ├── api/               서버 호출. 화면 코드에서 fetch를 직접 쓰지 않는다
    ├── utils/             날짜 계산 등 화면과 상관없는 계산
    ├── styles/            공통 스타일 (색 변수, 카드·버튼 모양). 11장
    └── index.css          스타일 시작점 (styles/를 불러옴)
```

- #7에서 만든 `api/`, `hooks/`, `utils/`, `components/`는 그대로 쓰고, `pages/`, `layouts/`, `routes.js`를 더했습니다.
- 처음에는 화면마다 `PagePlaceholder`(화면 이름과 들어갈 요소만 보여 주는 뼈대)를 두고 하나씩 실제 화면으로 바꿨습니다. 지금은 모든 화면이 구현되어 있습니다.
- 화면을 옮겨도 이어져야 하는 상태(사진 업로드 목록, 붙여넣은 글 분석)는 `components/UploadsProvider.jsx`가 앱 맨 위에서 들고 있습니다.

## 3. 화면 목록과 주소

| 화면 | 주소 | 파일 | 하단 탭 | 사용자 스토리 |
|---|---|---|---|---|
| 홈 (대시보드) | `/` | `HomePage.jsx` | O | US-19, US-09 |
| 캘린더 | `/calendar` | `CalendarPage.jsx` | O | US-21, US-22 |
| + (캡처 올리기·텍스트 붙여넣기) | `/add` | `AddPage.jsx` | O | US-01, US-02 |
| 저장 장소 | `/places` | `PlacesPage.jsx` | O | US-10, US-20 |
| 쿠폰 보관함 | `/coupons` | `CouponsPage.jsx` | O | US-14, US-20 |
| 직접 등록 (할 일·약속·장소 등) · 직접 입력 (분석 실패) | `/add/manual` (약속 `?type=appointment`, 장소 `?type=place&area=동네`, 날짜 `?date=YYYY-MM-DD`) | `ManualEntryPage.jsx` | | US-10 |
| 원본 상세 | `/captures/:captureId` | `CapturePage.jsx` | | US-05, 06, 12, 13, 14, 17 |
| 행동 추가 | `/captures/:captureId/actions/new` | `ActionNewPage.jsx` | | US-06 |
| 공유하기 전 설정 | `/captures/:captureId/share` | `ShareSetupPage.jsx` | | US-15, US-18 |
| 행동 수정 | `/actions/:actionId/edit` | `ActionEditPage.jsx` | | US-06, US-08 |
| 계좌번호 원본 대조 | `/actions/:actionId/compare` | `AccountComparePage.jsx` | | US-13 |
| 공유 열람 (로그인 없음) | `/s/:token` | `ShareViewPage.jsx` | | US-15, US-16 |
| 없는 주소 | 그 밖의 주소 | `NotFoundPage.jsx` | | – |

- 하단 탭: **홈 / 캘린더 / + / 저장 장소 / 쿠폰**
- 원본 상세는 게시물 종류(`category`)마다 같은 화면에서 보이는 부분만 달라집니다.
  - `gifticon`: 쿠폰 이미지 크게 보기, 쿠폰 코드 복사
  - `place`: 행동 카드 대신 장소 정보와 지도 버튼
  - `notice`: 공유 버튼과 체크 현황
  - 약속·참석 일정이 있고 동네가 있으면: 같은 동네 저장 장소 추천, 근처 맛집·카페 찾기, 일정 장소를 저장 장소에 담기
  - 썸네일: 이미지 원본은 사진, 붙여넣은 글 원본은 원문 앞부분(누르면 원문 전체), 직접 등록은 "직접 등록"

## 4. 화면 이동 흐름

```mermaid
flowchart LR
  subgraph tabs[하단 탭]
    home[홈]
    cal[캘린더]
    add[+]
    places[저장 장소]
    coupons[쿠폰]
  end

  push([알림 누름]) --> capture
  home --> capture[원본 상세]
  cal --> capture
  places --> capture
  coupons --> capture
  add --> capture
  add --> manual[직접 등록·입력<br/>종류 '약속'이면 약속 등록]
  cal --> manual
  capture --> manual

  capture --> edit[행동 수정]
  capture --> actnew[행동 추가]
  capture --> compare[계좌번호 대조]
  capture --> share[공유하기 전 설정]
  share -. 링크 .-> view[공유 열람 /s/:token]
```

## 5. 뒤로 가기 규칙

- **뒤로 = 바로 전 화면.** 어느 화면에서 왔든 그 화면으로 돌아갑니다. (`hooks/useGoBack.js`)
- **전 화면이 없으면 홈으로.** 알림을 눌러 원본 상세가 바로 열린 경우 등. 저장 장소에서 여는 장소 상세는 저장 장소 목록으로 갑니다.
- **저장·삭제·추가 후에도 전 화면으로.** 다시 뒤로를 눌러도 방금 입력한 화면이 나오지 않게 합니다.
- 하단 탭 화면과 공유 열람 화면에는 뒤로 버튼이 없습니다.

## 6. 화면별 데이터

| 화면 | 보여주는 데이터 | 바꾸는 데이터 |
|---|---|---|
| 홈 | 오늘~7일 뒤 행동, 이번 주 행동, 날짜 없는 할 일, 7일 안에 만료되는 쿠폰, 공유 중인 공지 | 웹 푸시 구독·이메일 |
| 캘린더 | 한 달 동안의 행동 (주 보기는 한 주), 버튼을 누르면 옆에서 나오는 창에 날짜 없는 할 일 | – |
| + | 분석 결과 | 캡처·텍스트 분석 후 저장 |
| 직접 등록 (종류 '약속') | 같은 동네(`area_tag`)의 저장 장소 추천, 근처 맛집·카페 | 원본 1개(`input_type: manual`, `category: chat`) + 약속 행동 1개 |
| 직접 등록·입력 (그 밖의 종류) | 분석에 실패한 캡처 이미지 (있을 때만) | 원본 1개 + 행동 |
| 저장 장소 | `place` 원본을 `area_tag`별로 (동네마다 다른 색 이름표) | – |
| 쿠폰 보관함 | `gifticon` 원본의 만료 행동과 완료 여부 (만료 가까운 순, D-day) | – |
| 원본 상세 | 원본 1개 + 행동 목록 + 공유 체크 현황 + 같은 동네 저장 장소·근처 맛집·카페 | 원본 제목·요약, 원본 삭제, 행동 완료 체크, 참여 가능 인원(공유 중), 장소 담기 |
| 행동 수정·추가 | 행동 1개 | 행동 수정·추가·삭제 |
| 공유하기 전 설정 | 계좌번호와 근거 문장 | 공유 링크 만들기 (계좌번호 포함 여부. 빼면 글 속 계좌번호도 가림) |
| 공유 열람 | 공유된 원본의 제목·요약·행동 (이미지·근거 문장·주최자는 숨김) | 닉네임별 완료 체크 |

## 7. 화면 표시 규칙

| 항목 | 규칙 |
|---|---|
| 날짜 | `all_day: true`면 날짜만("종일"). 시간 없는 마감은 데이터 형식대로 23:59 |
| 지난 일정 | 회색 ("지남" 글자는 붙이지 않음) |
| 모든 행동을 마친 원본 | "할 일을 모두 마쳤어요" |
| 신뢰도 | `confidence`가 `low`·`medium`이면 노란 카드 + "확인이 필요해요" (US-05) |
| 경고 | `warnings`는 원본 상세 위 노란 칸. 날짜가 모두 올해면 "연도 추정" 경고는 서버가 빼고 보냄 |
| 준비 | `requirements`는 "준비: …"로 표시 (물건과 조건 모두) |
| 알림 시점 | "M/D HH:MM에 알림 · 이유". 수정 화면에서는 [일][시간][분] 전으로 입력 |
| 지도에서 보기 | 카카오맵 검색 링크. 행동에 장소(`location`)가 있을 때 |
| 체크 현황 | 행동마다 "완료 N명". 공유 중일 때 행사·티켓팅·약속·기타 행동에만 참여 가능 인원을 넣을 수 있고, 넣으면 "참여 N/인원명 · 미참여 N명" |
| 공유 버튼 | `category: notice` 원본에만 |

## 8. 알림 (프론트가 하는 일)

알림을 언제 보낼지 정하고 보내는 일은 백엔드가 합니다. 프론트는 아래 세 가지만 합니다.

1. **알림 허용:** 홈 위쪽 안내의 [알림 켜기] → 브라우저 허용 창 → 구독 정보를 서버에 저장. 켤 수 없으면 이메일 입력 (US-09)
2. **알림 표시와 이동:** 서비스 워커가 푸시를 받아 띄우고, 누르면 `/captures/:captureId`를 엽니다.
3. **알림 시점 변경:** 행동 수정에서 바꾼 `lead_time_minutes`를 저장합니다.

아이폰은 홈 화면에 추가한 뒤에만 웹 푸시가 되므로 안내 문구를 둡니다.

파일: 홈 안내 `components/PushBanner.jsx`, 켜기·이메일 저장 `hooks/usePushNotifications.js`, 서버 호출 `api/push.js`, 서비스 워커 `public/sw.js` (빌드 없이 `/sw.js`로 나감)

## 9. 백엔드와 맞춘 것

화면을 만들 때 Issue로 요청해 맞춘 내용입니다. API 모양은 [PRD 12장](./PRD.md#12-api-목록).

| 화면 | 맞춘 것 |
|---|---|
| 모든 화면 | 화면에 필요한 API 주소와 응답 모양, 사용자 구분 방법(익명 로그인 토큰) |
| + 탭, 원본 상세 | `/analyze`가 저장 후 `capture_id`를 돌려줌 |
| 직접 입력 | 분석에 실패한 캡처는 사진을 같이 보여 주고, 저장하면 원본 1개 + 행동 |
| 직접 등록 (종류 '약속') | 저장 후 같은 `area_tag` 장소 추천 (`GET /places?area_tag`), 근처 맛집·카페 (`GET /places/nearby`) |
| 공유하기 전 설정 | 링크를 만들면 공유 주소를 돌려줌 |
| 공유 열람·원본 상세 | 행동별로 완료한 닉네임 목록 |
| 알림 | 푸시에 원본 상세 주소와 `action_id` 포함 |

## 10. 화면 작업 방식

1. 화면(또는 기능)마다 Issue → `feat/화면이름` 브랜치
2. 커밋 타입: 새 화면·동작은 `feat:`, 색·배치만 바꾸면 `design:`
3. PR 본문에 무엇을, 왜 바꿨는지와 확인한 방법(빌드, 화면)을 적고, 승인 1명 후 머지

화면별 담당은 [PRD 2장](./PRD.md#2-팀), 팀원별 구현 내용은 [README](../README.md)에 있습니다.

## 11. 공통 스타일

모양은 목업(`docs/design/`)과 같게 맞춥니다. 새 화면은 아래 클래스를 먼저 쓰고, 그 화면에만 필요한 모양만 화면 CSS에 따로 둡니다. 색 코드는 직접 쓰지 말고 `styles/tokens.css`의 변수(예: `var(--c-muted)`)를 씁니다.

| 클래스 | 쓰는 곳 |
|---|---|
| `page-title`, `section-title`, `section-count`, `muted` | 화면 제목, 칸 제목, 제목 옆 개수, 흐린 글자 |
| `row`, `stack` | 양쪽 끝 정렬 한 줄, 세로로 쌓기 |
| `card` (+ `card-lg`, `card-title`, `card-foot`) | 카드. 원본 상세처럼 내용이 많으면 `card-lg` |
| `card is-warn` / `is-done` / `is-past` | 확인 필요(노랑) / 완료(파랑) / 지난 일정(회색). 7장 규칙 |
| `empty` | 내용이 없을 때 점선 칸 |
| `badge` (+ `is-danger`) | 행동 종류. 곧 만료되면 빨강 |
| `req-tag`, `evidence-box`, `name-pill` (+ `is-none`) | 준비물, 근거 문장, 완료한 사람 이름(안 한 사람은 회색) |
| `btn btn-primary` / `btn btn-ghost` | 큰 버튼 (파랑 / 흰색) |
| `chip`, `icon-btn` | 카드 안 실행 버튼, ‹ › 같은 작은 버튼 |
| `field`, `input` | 입력 칸과 라벨 |
| `details.fold` + `chev` | 접었다 펴는 칸과 화살표 |
