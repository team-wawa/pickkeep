"""사용자가 행동을 추가·수정할 때 비어 있는 알림 시점을 채운다. (AI 결과 후처리와 같은 기본값)"""

from app.services.ai import DEFAULT_LEAD_TIME

DEFAULT_REASON = "기본 알림 시점"


def fill_lead_time(changes: dict, current: dict | None = None) -> dict:
    """날짜가 생겼는데 알림 시점이 없으면 행동 종류별 기본값을 넣는다.

    - changes: 이번에 바꿀 칸 (이 dict 를 고쳐서 돌려준다)
    - current: 지금 DB에 있는 행동 (추가할 때는 None)
    - 사용자가 lead_time_minutes 를 직접 보냈으면 건드리지 않는다
    - 날짜가 없거나 visit 이면 알림 없음(null)
    """
    current = current or {}
    merged = {**current, **changes}
    action_type = merged.get("action_type") or "other"

    if "lead_time_minutes" in changes:
        return changes

    if not merged.get("datetime") or action_type == "visit":
        if current.get("lead_time_minutes") is not None or not current:
            changes["lead_time_minutes"] = None
        return changes

    if current.get("lead_time_minutes") is None:
        changes["lead_time_minutes"] = DEFAULT_LEAD_TIME.get(action_type, DEFAULT_LEAD_TIME["other"])
        if not merged.get("lead_time_reason"):
            changes["lead_time_reason"] = DEFAULT_REASON
    return changes
