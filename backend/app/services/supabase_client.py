"""Supabase 연결을 한 곳에서 만든다. 저장(db.py)과 로그인 확인(auth.py)이 같이 쓴다."""

from app import config

_client = None


def get_client():
    """Supabase 연결을 한 번만 만들고 계속 재사용한다. 비밀 키를 쓰므로 백엔드에서만 사용한다."""
    global _client
    if _client is None:
        # 키가 있을 때만 불러온다 (키 없이도 서버가 뜨게)
        from supabase import create_client

        _client = create_client(config.SUPABASE_URL, config.SUPABASE_SECRET_KEY)
    return _client
