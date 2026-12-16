"""원본(captures)·행동(actions) 1건 조회·수정·삭제. 테이블 구조는 docs/db-schema.sql 참고.

모든 함수가 user_id 를 같이 받아서, 다른 사람의 원본·행동은 없는 것처럼 다룬다 (None / False).
notify_at 은 DB 트리거가 다시 계산하므로 여기서 계산하지 않는다.
"""

from app import config
from app.services.supabase_client import get_client


# 원본 이미지 주소 유효 시간 (초)
IMAGE_URL_SECONDS = 60 * 60


def _first(response) -> dict | None:
    rows = response.data or []
    return rows[0] if rows else None


# ---------- 행동 ----------


def get_action(user_id: str, action_id: str) -> dict | None:
    response = (
        get_client()
        .table("actions")
        .select("*")
        .eq("id", action_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    return _first(response)


def update_action(user_id: str, action_id: str, changes: dict) -> dict | None:
    """바꾼 뒤의 행동을 돌려준다. 내 행동이 아니면 None."""
    response = (
        get_client()
        .table("actions")
        .update(changes)
        .eq("id", action_id)
        .eq("user_id", user_id)
        .execute()
    )
    return _first(response)


def insert_action(row: dict) -> dict:
    response = get_client().table("actions").insert(row).execute()
    return _first(response) or row


def delete_action(user_id: str, action_id: str) -> bool:
    """지웠으면 True. 공유 체크(share_checks)는 DB가 같이 지운다."""
    response = (
        get_client()
        .table("actions")
        .delete()
        .eq("id", action_id)
        .eq("user_id", user_id)
        .execute()
    )
    return bool(response.data)


# ---------- 원본 ----------


def capture_exists(user_id: str, capture_id: str) -> bool:
    response = (
        get_client()
        .table("captures")
        .select("id")
        .eq("id", capture_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    return bool(response.data)


def get_capture(user_id: str, capture_id: str) -> dict | None:
    """원본 1개와 그 행동 전부. 내 원본이 아니면 None."""
    response = (
        get_client()
        .table("captures")
        .select("*, actions(*)")
        .eq("id", capture_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    return _first(response)


def update_capture(user_id: str, capture_id: str, changes: dict) -> bool:
    response = (
        get_client()
        .table("captures")
        .update(changes)
        .eq("id", capture_id)
        .eq("user_id", user_id)
        .execute()
    )
    return bool(response.data)


def delete_capture(user_id: str, capture_id: str) -> dict | None:
    """지운 원본을 돌려준다 (이미지 경로 확인용). 행동·공유 링크·체크는 DB가 같이 지운다."""
    response = (
        get_client()
        .table("captures")
        .delete()
        .eq("id", capture_id)
        .eq("user_id", user_id)
        .execute()
    )
    return _first(response)


# ---------- 이미지 ----------


def image_url(image_path: str | None) -> str | None:
    """Storage 경로 → 화면에서 열 수 있는 주소 (1시간 유효). 실패하면 None (화면은 이미지 없이 보임)."""
    if not image_path:
        return None
    try:
        signed = get_client().storage.from_(config.SUPABASE_BUCKET).create_signed_url(
            image_path, IMAGE_URL_SECONDS
        )
    except Exception as e:
        print(f"[이미지 주소 실패] {image_path}: {e}")
        return None
    return signed.get("signedURL") or signed.get("signedUrl")


def remove_image(image_path: str | None) -> None:
    """원본을 지울 때 Storage 이미지도 지운다. 실패해도 원본 삭제는 그대로 둔다."""
    if not image_path:
        return
    try:
        get_client().storage.from_(config.SUPABASE_BUCKET).remove([image_path])
    except Exception as e:
        print(f"[이미지 삭제 실패] {image_path}: {e}")
