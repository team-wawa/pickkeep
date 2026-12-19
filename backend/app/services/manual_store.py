"""저장 장소 조회, 직접 등록한 원본·행동 저장 (약속 등록·직접 입력). 테이블 구조는 docs/db-schema.sql 참고."""

from app.services.supabase_client import get_client


def list_places(user_id: str) -> list[dict]:
    """내가 저장한 장소 캡처(category=place). 최근 것부터.

    주소는 원본이 아니라 방문(visit) 행동의 location 에 있어서 행동도 같이 가져온다 (#124).
    동네로 거르기는 "성수동"과 "성수"를 같은 동네로 보려고 DB가 아니라 라우터에서 한다.
    """
    response = (
        get_client()
        .table("captures")
        .select("id, title, summary, area_tag, created_at, actions(action_type, location)")
        .eq("user_id", user_id)
        .eq("category", "place")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def save_capture_with_actions(capture_row: dict, action_rows: list[dict]) -> list[dict]:
    """원본 1줄 + 행동 여러 줄 저장. 저장된 행동을 돌려준다 (notify_at 은 DB 트리거가 채운 값).

    행동 저장이 실패하면 방금 만든 원본을 지워서, 행동 없는 빈 원본이 남지 않게 한다.
    """
    client = get_client()
    client.table("captures").insert(capture_row).execute()
    if not action_rows:
        return []
    try:
        response = client.table("actions").insert(action_rows).execute()
    except Exception:
        client.table("captures").delete().eq("id", capture_row["id"]).execute()
        raise
    return response.data or action_rows
