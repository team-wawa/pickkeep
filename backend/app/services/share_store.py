"""공유 링크(shares)와 공유받은 사람의 체크(share_checks) 조회·저장. 테이블 구조는 docs/db-schema.sql 참고.

공유한 사람 쪽 함수는 user_id 를 같이 받아서, 남의 공유 링크는 없는 것처럼 다룬다 (None).
"""

from app.services.supabase_client import get_client


def _first(response) -> dict | None:
    rows = response.data or []
    return rows[0] if rows else None


def get_share_for_capture(user_id: str, capture_id: str) -> dict | None:
    """이 공지(원본)의 공유 링크. 공지 1개당 링크는 1개 (capture_id unique). 없으면 None."""
    response = (
        get_client()
        .table("shares")
        .select("*")
        .eq("capture_id", capture_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    return _first(response)


def insert_share(row: dict) -> dict:
    """새 공유 링크 저장. row: capture_id, user_id, token, include_fields"""
    response = get_client().table("shares").insert(row).execute()
    return _first(response) or row


def update_share_fields(user_id: str, share_id: str, include_fields: dict) -> dict | None:
    """공유 항목(계좌번호 포함 여부 등)만 바꾼다. 토큰은 그대로라 이미 보낸 링크가 끊기지 않는다."""
    response = (
        get_client()
        .table("shares")
        .update({"include_fields": include_fields})
        .eq("id", share_id)
        .eq("user_id", user_id)
        .execute()
    )
    return _first(response)


def list_done_checks(share_id: str) -> list[dict]:
    """완료 체크한 사람 목록. 체크를 푼 줄(done=false)은 빼고, 먼저 체크한 순서로."""
    response = (
        get_client()
        .table("share_checks")
        .select("action_id, nickname")
        .eq("share_id", share_id)
        .eq("done", True)
        .order("updated_at")
        .execute()
    )
    return response.data or []
