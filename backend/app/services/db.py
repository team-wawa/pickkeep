"""분석 결과를 Supabase 에 저장하고 조회한다. 테이블 구조는 docs/db-schema.sql 참고."""

import uuid
from datetime import datetime

import httpx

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

# 저장 중 연결이 끊겼을 때 몇 번까지 시도할지 (처음 1번 + 다시 1번)
SAVE_ATTEMPTS = 2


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
    capture_id = str(uuid.uuid4())

    # 원본: 이미지는 Storage 에 올리고 경로를, 글은 원문을 그대로 captures 에 둔다
    image_path = None
    if image_bytes is not None:
        input_type = "image"
        image_path = f"{capture_id}.{EXTENSIONS.get(mime_type, 'bin')}"
    else:
        input_type = "text"

    source = result.get("source", {})
    capture_row = {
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
    # 행동 id 도 여기서 정해 둔다. 다시 저장할 때 같은 id 로 덮어써서 행동이 두 번 생기지 않게
    action_rows = [
        {
            "id": str(uuid.uuid4()),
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

    # 여러 장을 동시에 저장하다 Supabase 연결이 끊기는 일이 있어서 한 번 더 시도한다.
    # 모든 단계를 같은 id 로 덮어쓰게 해 두어서, 첫 시도가 중간까지 저장됐어도 중복이 생기지 않는다
    for attempt in range(1, SAVE_ATTEMPTS + 1):
        try:
            _write_capture(get_client(), capture_row, action_rows, image_bytes, mime_type)
            return capture_id
        except httpx.TransportError as e:
            if attempt == SAVE_ATTEMPTS:
                raise
            print(f"[저장 재시도] {attempt}번째 저장 중 연결 끊김: {e}")
    return capture_id  # 도달하지 않음 (마지막 시도 실패는 위에서 다시 던진다)


def _write_capture(client, capture_row, action_rows, image_bytes, mime_type) -> None:
    """캡처 원본·captures 1줄·actions 여러 줄을 저장한다. 같은 값으로 다시 불러도 결과가 같다."""
    # 1. 이미지 원본. upsert: 첫 시도에서 이미 올라갔으면 덮어쓴다
    if image_bytes is not None:
        client.storage.from_(config.SUPABASE_BUCKET).upload(
            capture_row["image_path"], image_bytes, {"content-type": mime_type, "upsert": "true"}
        )

    # 2. captures 테이블에 캡처 원본 1줄
    client.table("captures").upsert(capture_row).execute()

    # 3. actions 테이블에 행동 여러 줄
    if action_rows:
        client.table("actions").upsert(action_rows).execute()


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
