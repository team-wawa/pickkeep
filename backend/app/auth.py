"""로그인 확인. 프론트가 보낸 Supabase 익명 로그인 토큰으로 누가 요청했는지 알아낸다."""

from typing import Optional

from fastapi import Header, HTTPException

from app import config
from app.services.supabase_client import get_client


def get_user_id(authorization: Optional[str] = Header(default=None)) -> Optional[str]:
    """요청 헤더의 로그인 토큰을 확인하고 사용자 id 를 돌려준다.

    - 프론트는 `Authorization: Bearer <토큰>` 헤더로 토큰을 보낸다.
    - Supabase 설정이 없으면(키 없이 개발할 때) 확인을 건너뛰고 None 을 돌려준다.
    - 토큰이 없거나 틀리면 401 로 막는다.
    """
    if not config.USE_DB:
        return None

    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "로그인이 필요해요.")
    token = authorization[len("bearer "):].strip()
    if not token:
        raise HTTPException(401, "로그인이 필요해요.")

    try:
        response = get_client().auth.get_user(token)
    except Exception:
        raise HTTPException(401, "로그인 정보가 올바르지 않아요. 새로고침 후 다시 시도해 주세요.")

    user = getattr(response, "user", None)
    if user is None:
        raise HTTPException(401, "로그인 정보가 올바르지 않아요. 새로고침 후 다시 시도해 주세요.")
    return user.id
