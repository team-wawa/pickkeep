# 개발 규칙

팀이 처음에 정하고 끝까지 지킨 저장소 사용 규칙입니다. 앱 소개와 실행 방법은 [README](README.md), [HOW_TO_RUN](HOW_TO_RUN.md)에 있습니다.

## 처음 세팅하기

### GitHub Desktop 사용 시

1. GitHub Desktop 설치 후 **File → Options → Accounts**에서 GitHub 계정으로 로그인합니다.
2. **File → Options → Git**에서 Name과 Email이 GitHub 계정과 같은지 확인합니다.
3. **File → Clone repository** → 우리 팀 레포 선택 → 저장할 위치 지정 → **Clone**

### 터미널 사용 시

```bash
# 1. 레포 받기
git clone [레포 주소]

# 2. git 사용자 정보를 GitHub 계정과 똑같이 맞추기
git config --global user.name "깃허브아이디"
git config --global user.email "깃허브에 가입한 이메일"

# 3. 제대로 들어갔는지 확인
git config user.email
```

> ⚠️ git 이메일이 GitHub 계정 이메일과 다르면 커밋이 본인 기여로 잡히지 않습니다. 작업 시작 전에 꼭 확인하세요.

---

## 작업 흐름

```
Issue 등록 → 브랜치 생성 → 커밋 → push → PR 생성 → 리뷰(승인 1명) → 병합
```

1. 할 일을 **Issue**로 먼저 등록하고 담당자를 지정합니다.
2. 최신 main을 받은 뒤 작업 브랜치를 만듭니다.
3. 작업하면서 작게 자주 커밋합니다.
4. 브랜치를 push하고 **PR**을 만듭니다. PR 본문에 관련 Issue 번호를 적습니다. (예: `closes #3`)
5. 팀원 **1명 이상 승인**을 받으면 병합합니다.

### GitHub Desktop 사용 시

1. 상단 **Current branch**를 `main`으로 바꾸고 **Fetch origin → Pull origin**으로 최신 상태를 받습니다.
2. **Current branch → New branch** → 이름 입력 (예: `feat/upload`) → Create branch
   - "Create branch based on..."이 `main`인지 확인합니다.
3. 코드를 작업하면 왼쪽 **Changes** 탭에 바뀐 파일이 보입니다.
   - 이번 커밋에 넣을 파일만 체크합니다.
4. 왼쪽 아래 **Summary**에 커밋 메시지를 씁니다. (예: `feat: 스크린샷 업로드 화면 추가 (#3)`) → **Commit to feat/upload**
   - 아래 버튼에 적힌 브랜치 이름이 `main`이 아닌지 꼭 확인합니다.
5. 상단 **Publish branch**(처음) 또는 **Push origin**(이후)을 누릅니다.
6. **Preview Pull Request → Create pull request**를 누르면 브라우저에서 PR 작성 화면이 열립니다.
7. PR 병합 후에는 다시 `main`으로 바꾸고 **Pull origin**으로 최신 상태를 받습니다.

### 터미널 사용 시

```bash
git checkout main
git pull origin main
git checkout -b feat/upload

# 작업 후
git add .
git commit -m "feat: 스크린샷 업로드 화면 추가 (#3)"
git push origin feat/upload
```

---

## 브랜치 규칙

| 브랜치 | 용도 |
|---|---|
| `main` | 항상 실행 가능한 상태 유지. **직접 push 금지**, PR로만 병합 |
| `feat/기능명` | 새 기능 개발 (예: `feat/upload`) |
| `fix/버그명` | 버그 수정 (예: `fix/date-parse-error`) |
| `docs/내용` | 문서 수정 (예: `docs/readme`) |

- 브랜치 이름은 영어 소문자, 단어 사이는 `-`로 연결합니다.
- 병합된 브랜치는 자동으로 삭제됩니다.

---

## 커밋 규칙

**형식**

```
타입: 작업 내용 (#이슈번호)
```

예시: `feat: 스크린샷 업로드 화면 추가 (#3)`, `fix: 기프티콘 유효기간 날짜 인식 오류 수정 (#12)`, `design: 일정 카드 색상 변경 (#8)`

**타입**

| 타입 | 언제 쓰나요 |
|---|---|
| `feat` | 새 기능 추가 |
| `fix` | 버그 수정 |
| `docs` | 문서 수정 (README 등) |
| `design` | 화면 디자인 변경 (CSS, 레이아웃, 색상, 아이콘 등 UI) |
| `style` | 코드 형식 수정 (들여쓰기, 세미콜론 등, 동작 변화 없음) |
| `refactor` | 동작은 그대로, 코드 구조 개선 |
| `test` | 테스트 코드 추가·수정 |
| `chore` | 설정, 패키지 설치 등 기타 작업 |

**지켜주세요**

- 한 커밋에는 **한 가지 작업**만 담습니다.
- 크게 한 번보다 **작게 자주** 커밋합니다.
- 작업 내용은 **한국어**로, 무엇을 했는지 알 수 있게 씁니다. (`수정`, `ㅇㅇ` ❌)
- 메시지 끝에 **관련 Issue 번호**를 붙입니다. (예: `(#3)`) 번호를 붙이면 GitHub에서 Issue와 커밋이 자동으로 연결됩니다.
- Issue가 없는 작업이라면 먼저 Issue를 만들고 시작합니다.
- **API 키, 비밀번호, `.env` 파일은 절대 커밋하지 않습니다.**

---

## PR 규칙

- PR 제목도 커밋 규칙과 같은 형식으로 씁니다. (예: `feat: 스크린샷 업로드 화면 추가 (#3)`)
- 본문에는 **무엇을, 왜** 바꿨는지와 관련 Issue 번호를 적습니다.
- 팀원 **1명 이상 승인** 후 병합합니다.
- 병합 방식은 **Merge commit**으로 통일합니다. (Squash 사용 안 함)
- 충돌이 나면 PR을 올린 사람이 해결하고, 어려우면 디스코드에 공유합니다.
  - GitHub Desktop에서는 **Branch → Update from main**으로 최신 main을 내 브랜치에 합친 뒤, 충돌 난 파일을 열어 수정하고 커밋합니다.

---

## 팀 운영 규칙

| 항목 | 정한 것 |
|---|---|
| 연락 채널 | 디스코드 |
| 회의 | 매주 월요일 인공지능 프로그래밍 수업 시간 중 주어진 시간 |
| 진행 공유 | 매주 일요일 디스코드에 각자 한 주 동안 한 일을 올림 |
| 최종 결정 | 의견이 갈리면 조장(김서윤)이 정함 |
| 범위·우선순위 | PRD에서 P0(필수) · P1(여유가 되면) · P2(향후)로 나눔 |
| 태스크 관리 | 주차별 상위 이슈(#3, #5, #6)에 각자 하위 이슈를 걸어 진행 상황 공유 |
| 코드 리뷰 | 모든 PR은 팀원 1명 이상 승인 후 머지 (`main` 브랜치 보호). 수정 요청이 있으면 고친 뒤 다시 리뷰 요청 |
| 코드 형식 | 프론트는 Prettier(`frontend/.prettierrc`, 세미콜론 없음·작은따옴표) |
| 비밀 키 | `.env`는 커밋하지 않음. 키 값은 디스코드·PR에 붙이지 않음 |
