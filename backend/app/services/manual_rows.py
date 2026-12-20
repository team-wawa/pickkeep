"""직접 등록한 약속·할 일을 DB에 넣을 행으로 바꾼다 (POST /appointments, POST /captures/manual).

- 원본 input_type 은 manual (AI 분석 없이 사람이 직접 넣음)
- 행동은 사람이 직접 넣었으니 confidence high, edited_by_user true ("확인이 필요해요"가 뜨지 않게)
- 알림 시점은 행동 종류별 기본값 (app/services/action_defaults.py, AI 후처리와 같은 값)
- 요청 값은 pydantic 모델의 model_dump(mode="json") 결과 (dict)
"""

import uuid

from app.services.action_defaults import fill_lead_time


def _action_row(capture_id: str, user_id: str, values: dict) -> dict:
    row = {
        "capture_id": capture_id,
        "user_id": user_id,
        "action_type": values.get("action_type") or "other",
        "title": values["title"],
        "datetime": values.get("datetime"),
        "all_day": bool(values.get("all_day")),
        "location": values.get("location"),
        "quick_actions": values.get("quick_actions") or [],
        "confidence": "high",
        "edited_by_user": True,
    }
    return fill_lead_time(row)


def appointment_rows(body: dict, user_id: str) -> tuple[dict, list[dict]]:
    """약속 1건 → 원본 1줄 + appointment 행동 1줄"""
    capture_id = str(uuid.uuid4())
    capture = {
        "id": capture_id,
        "user_id": user_id,
        "input_type": "manual",
        "category": "chat",  # 약속 원본은 '대화·약속' (other 로 두면 상세 화면 배지가 '기타'로 나옴)
        "title": body["title"],
        "area_tag": body.get("area_tag"),
    }
    action = _action_row(capture_id, user_id, {**body, "action_type": "appointment"})
    return capture, [action]


def manual_capture_rows(body: dict, user_id: str) -> tuple[dict, list[dict]]:
    """직접 입력 → 원본 1줄 + 할 일 여러 줄. image_path 는 저장하지 않는다 (request_schemas 참고).
    공지는 보낸 곳(organizer), 장소는 동네(area_tag)와 위치(location), 기프티콘은 사용처(location)와 쿠폰 번호(quick_actions)를 같이 받는다."""
    capture_id = str(uuid.uuid4())
    capture = {
        "id": capture_id,
        "user_id": user_id,
        "input_type": "manual",
        "category": body.get("category") or "other",
        "title": body["title"],
        "summary": body.get("description"),
        "organizer": body.get("organizer"),
        "area_tag": body.get("area_tag"),
    }
    actions = [_action_row(capture_id, user_id, a) for a in body.get("actions") or []]
    return capture, actions
