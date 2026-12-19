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


# ---------- 공유받은 사람 쪽 (로그인 없이 링크 토큰으로) ----------

# 공유 페이지에 보낼 행동 칸. 근거 문장(evidence)·AI 원본 같은 칸은 처음부터 가져오지 않는다
SHARED_ACTION_COLUMNS = "id, action_type, title, datetime, all_day, location, requirements, quick_actions, capacity"


def get_share_by_token(token: str) -> dict | None:
    """링크 토큰으로 공유 링크 찾기. 없으면 None."""
    response = get_client().table("shares").select("*").eq("token", token).limit(1).execute()
    return _first(response)


def get_shared_capture(capture_id: str) -> dict | None:
    """공유 페이지에 보여 줄 공지 제목·요약과 행동. 원본 이미지·주최자는 가져오지 않는다."""
    response = (
        get_client()
        .table("captures")
        .select(f"title, summary, actions({SHARED_ACTION_COLUMNS})")
        .eq("id", capture_id)
        .limit(1)
        .execute()
    )
    return _first(response)


def get_action_in_capture(capture_id: str, action_id: str) -> dict | None:
    """이 공지에 들어 있는 행동인지 확인 (다른 공지의 행동은 체크 못 하게). 참여 가능 인원도 같이."""
    response = (
        get_client()
        .table("actions")
        .select("id, capacity")
        .eq("id", action_id)
        .eq("capture_id", capture_id)
        .limit(1)
        .execute()
    )
    return _first(response)


def save_check(share_id: str, action_id: str, nickname: str, done: bool, now: str) -> None:
    """완료 체크 저장. 같은 사람이 같은 행동을 다시 누르면 같은 줄을 고친다 (unique share_id·action_id·nickname)."""
    row = {"share_id": share_id, "action_id": action_id, "nickname": nickname, "done": done, "updated_at": now}
    get_client().table("share_checks").upsert(row, on_conflict="share_id,action_id,nickname").execute()


# ---------- 내가 공유 중인 공지 목록 (홈) ----------


def list_my_shares(user_id: str) -> list[dict]:
    """내 공유 링크 전부 + 공지 제목·행동. 최근에 공유한 것부터."""
    response = (
        get_client()
        .table("shares")
        .select("id, capture_id, token, created_at, captures(title, actions(id, title, datetime, all_day, status, capacity))")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def list_done_checks_for_shares(share_ids: list[str]) -> list[dict]:
    """여러 공유 링크의 완료 체크를 한 번에 (공지마다 따로 묻지 않게). done=true 만."""
    if not share_ids:
        return []
    response = (
        get_client()
        .table("share_checks")
        .select("share_id, action_id")
        .in_("share_id", share_ids)
        .eq("done", True)
        .execute()
    )
    return response.data or []
