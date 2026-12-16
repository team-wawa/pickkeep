import os

from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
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
