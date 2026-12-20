"""분석 결과를 Supabase 에 저장하고 조회한다. 테이블 구조는 docs/db-schema.sql 참고."""

import uuid
from datetime import datetime

from app import config
from app.services.supabase_client import get_client

# 파일 형식별 확장자
EXTENSIONS = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/webp": "webp",
    "image/heic": "heic",
    "image/heif": "heif",
}


def save_capture(
    result: dict,
    *,
    image_bytes: bytes | None = None,
    mime_type: str | None = None,
    raw_text: str | None = None,
    ai_raw: dict | None = None,
    user_id: str | None = None,
) -> str:
    """분석 결과를 원본과 함께 저장하고, 저장된 캡처의 id 를 돌려준다.

    원본은 이미지(image_bytes, mime_type)나 붙여넣은 글(raw_text) 중 하나를 넘긴다.
    ai_raw: 후처리 전 AI 원본 응답 (디버깅·정확도 평가용으로 그대로 저장)
    user_id: 올린 사람 (익명 로그인 사용자 id). 캡처와 행동 모두에 같은 값을 넣는다
    """
    client = get_client()
    capture_id = str(uuid.uuid4())

    # 1. 원본: 이미지는 Storage 에 올리고 경로를, 글은 원문을 그대로 captures 에 둔다
    image_path = None
    if image_bytes is not None:
        input_type = "image"
        image_path = f"{capture_id}.{EXTENSIONS.get(mime_type, 'bin')}"
        client.storage.from_(config.SUPABASE_BUCKET).upload(
            image_path, image_bytes, {"content-type": mime_type}
        )
    else:
        input_type = "text"

    # 2. captures 테이블에 캡처 원본 1줄
    source = result.get("source", {})
    client.table("captures").insert(
        {
            "id": capture_id,
            "user_id": user_id,
            "input_type": input_type,
            "image_path": image_path,
            "raw_text": raw_text,
            "category": source.get("category"),
            "title": source.get("title"),
            "summary": source.get("summary"),
            "organizer": source.get("organizer"),
            "area_tag": source.get("area_tag"),
            "warnings": result.get("warnings", []),
            "ai_raw": ai_raw,
        }
    ).execute()

    # 3. actions 테이블에 행동 여러 줄
    rows = [
        {
            "capture_id": capture_id,
            "user_id": user_id,
            "action_type": action["action_type"],
            "title": action.get("title") or "제목 없음",
            "datetime": action.get("datetime"),
            "all_day": action.get("all_day", False),
            "location": action.get("location"),
            "evidence": action.get("evidence"),
            "confidence": action.get("confidence"),
            "lead_time_minutes": action.get("lead_time_minutes"),  # visit 등은 null
            "lead_time_reason": action.get("lead_time_reason"),
            "quick_actions": action.get("quick_actions", []),
            "requirements": action.get("requirements", []),
        }
        for action in result.get("actions", [])
    ]
    if rows:
        client.table("actions").insert(rows).execute()

    return capture_id


def list_actions_in_range(user_id: str, start: datetime, end: datetime) -> list[dict]:
    """내 행동 중 start 이상 end 미만인 것을 날짜순으로 돌려준다. 캡처 제목도 같이 가져온다.

    - 날짜(datetime)가 없는 행동(visit 등)은 기간 조건에 걸리지 않아 빠진다
    - 다른 사람 행동은 user_id 조건으로 빠진다
    """
    response = (
        get_client()
        .table("actions")
        .select("*, captures(title, category)")  # category: 쿠폰 탭이 기프티콘만 고르게 (#127)
        .eq("user_id", user_id)
        .gte("datetime", start.isoformat())
        .lt("datetime", end.isoformat())
        .order("datetime")
        .execute()
    )
    return response.data or []


def list_undated_actions(user_id: str) -> list[dict]:
    """내 행동 중 날짜가 없고 아직 끝내지 않은 것을 최근에 만든 순으로 돌려준다. (홈 "날짜 없는 할 일")

    - 기간 조회(list_actions_in_range)에 걸리지 않는 행동을 홈에서 볼 수 있게 한다
      예) 유효기간이 안 보이는 기프티콘의 "교환하기", 날짜 없는 공지의 할 일
    - 장소의 "가보기"(visit)는 저장 장소 탭에서 보므로 뺀다
    - 완료(done)한 행동은 뺀다
    """
    response = (
        get_client()
        .table("actions")
        .select("*, captures(title, category)")
        .eq("user_id", user_id)
        .is_("datetime", "null")
        .eq("status", "todo")
        .neq("action_type", "visit")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []
