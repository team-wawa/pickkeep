"""라우터들이 같이 쓰는 로그인·DB 오류 처리."""

from typing import Optional

from fastapi import HTTPException

from app import config


def require_user(user_id: Optional[str]) -> str:
    """Supabase 설정이 없으면(키 없이 화면만 만들 때) 저장된 원본·행동이 없으니 쓸 수 없다."""
    if not config.USE_DB or user_id is None:
        raise HTTPException(503, "서버에 DB 설정이 없어 쓸 수 없어요. (backend/.env 확인)")
    return user_id


def db_call(what: str, fn, *args):
    """DB 함수를 부르고, 실패하면 자세한 내용은 서버 로그에만 남기고 500 을 돌려준다."""
    try:
        return fn(*args)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[DB 오류] {what}: {e}")
        raise HTTPException(500, f"{what}하지 못했어요. 잠시 후 다시 시도해 주세요.")


def reject_nulls(changes: dict, not_null: set[str]) -> None:
    """비울 수 없는 칸에 null 을 보내면 400."""
    for field in sorted(not_null):
        if field in changes and changes[field] is None:
            raise HTTPException(400, f"{field} 칸은 비울 수 없어요.")
