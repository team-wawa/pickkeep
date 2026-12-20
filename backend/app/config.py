import os

from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
# AI가 답하기 전에 얼마나 생각할지: minimal / low / medium / high. 낮을수록 빠르다.
# 비워 두면 모델 기본값을 쓴다. 정확도가 떨어지는지 정확도 테스트로 같이 확인할 것
GEMINI_THINKING_LEVEL = os.getenv("GEMINI_THINKING_LEVEL", "").strip().lower()
if GEMINI_THINKING_LEVEL not in {"", "minimal", "low", "medium", "high"}:
    print(f"[설정] GEMINI_THINKING_LEVEL 값 '{GEMINI_THINKING_LEVEL}'을 몰라서 모델 기본값을 써요")
    GEMINI_THINKING_LEVEL = ""
FRONTEND_ORIGINS = [
    o.strip()
    for o in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173").split(",")
    if o.strip()
]

# 키가 없으면 AI를 부르지 않고 예시 데이터를 돌려준다 (프론트 개발용)
USE_MOCK = not GEMINI_API_KEY

# 업로드 허용 형식과 최대 크기
ALLOWED_TYPES = {"image/png", "image/jpeg", "image/webp", "image/heic", "image/heif"}
MAX_FILE_MB = 10
MAX_TEXT_CHARS = 5000  # 붙여넣은 글 최대 글자 수 (긴 대화 통째 붙여넣기 방지)

# Supabase 연결 정보. 비어 있으면 저장을 건너뛴다 (키 없이도 서버가 뜨게)
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY", "").strip()
SUPABASE_BUCKET = "screenshots"
USE_DB = bool(SUPABASE_URL and SUPABASE_SECRET_KEY)

# 웹 푸시 (VAPID 키). 만들기: python scripts/make_vapid_keys.py
VAPID_PUBLIC_KEY = os.getenv("VAPID_PUBLIC_KEY", "").strip()
VAPID_PRIVATE_KEY = os.getenv("VAPID_PRIVATE_KEY", "").strip()
VAPID_SUBJECT = os.getenv("VAPID_SUBJECT", "").strip()  # 예) mailto:team@example.com
USE_PUSH = bool(VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY and VAPID_SUBJECT)

# 프론트 주소 (알림을 누르면 열 화면 주소). 비어 있으면 FRONTEND_ORIGINS 의 첫 번째
FRONTEND_URL = (os.getenv("FRONTEND_URL", "").strip() or FRONTEND_ORIGINS[0]).rstrip("/")

# 이메일 알림 (웹 푸시를 못 받는 사람용). 비어 있으면 이메일은 건너뛴다
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587") or 587)
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()
SMTP_FROM = os.getenv("SMTP_FROM", "").strip()
USE_EMAIL = bool(SMTP_HOST and SMTP_FROM)

# pg_cron 이 POST /reminders/send 를 부를 때 보내는 비밀 값. 비어 있으면 발송 API 를 막는다
REMINDER_SECRET = os.getenv("REMINDER_SECRET", "").strip()

# 카카오 로컬 API 키 (근처 맛집·카페 검색, GET /places/nearby). 카카오 디벨로퍼스의 REST API 키
# 비어 있으면 검색을 꺼 두고, 화면은 카카오맵 검색 링크만 보여 준다 (키 없이도 서버가 뜨게)
KAKAO_REST_API_KEY = os.getenv("KAKAO_REST_API_KEY", "").strip()
USE_PLACE_SEARCH = bool(KAKAO_REST_API_KEY)
