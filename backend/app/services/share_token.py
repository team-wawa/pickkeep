"""공유 링크에 들어가는 토큰과 링크 주소 만들기."""

import secrets

from app import config

# token_urlsafe(16) → 22글자. 링크만 알면 누구나 열 수 있으므로 추측할 수 없는 길이로
TOKEN_BYTES = 16


def new_token() -> str:
    """공유 링크용 랜덤 토큰. 링크 주소에 그대로 넣을 수 있는 글자만 쓴다 (A-Z a-z 0-9 - _)."""
    return secrets.token_urlsafe(TOKEN_BYTES)


def share_url(token: str) -> str:
    """공유받은 사람이 여는 주소. 프론트 공유 열람 화면(App.jsx 의 /s/:token)이다.

    프론트 주소는 FRONTEND_ORIGINS 의 첫 번째 값. 배포하면 .env 에서 Vercel 주소를 첫 번째로 둔다.
    """
    base = config.FRONTEND_ORIGINS[0].rstrip("/") if config.FRONTEND_ORIGINS else ""
    return f"{base}/s/{token}"
