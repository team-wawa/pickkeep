"""알림 문구 만들기와 실제 발송 (웹 푸시, 이메일).

웹 푸시로 보내는 내용(JSON): {"title", "body", "url", "action_id"}
프론트 서비스워커는 이 값으로 알림을 띄우고, 알림을 누르면 url 을 연다.
"""

from datetime import datetime, timedelta, timezone

from app import config

KST = timezone(timedelta(hours=9))
WEEKDAYS = "월화수목금토일"

EMOJI = {
    "submission": "📝",
    "payment": "💸",
    "refund": "↩️",
    "ticketing": "🎟️",
    "event": "📅",
    "appointment": "🤝",
    "expiry": "⏰",
}
DEFAULT_EMOJI = "🔔"


def when_text(action: dict) -> str:
    """행동 날짜를 '12월 20일(토) 18:00' 처럼. 종일 일정은 시간 없이."""
    value = action.get("datetime")
    if not value:
        return ""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(KST)
    text = f"{dt.month}월 {dt.day}일({WEEKDAYS[dt.weekday()]})"
    if not action.get("all_day"):
        text += f" {dt:%H:%M}"
    return text


def build_message(action: dict) -> dict:
    """행동 1건 → 알림 내용. 예) 제목 "📝 MT 신청하기", 본문 "12월 20일(토) 18:00 · 하루 전 알림" """
    emoji = EMOJI.get(action.get("action_type"), DEFAULT_EMOJI)
    body = " · ".join(p for p in (when_text(action), action.get("lead_time_reason") or "") if p)
    return {
        "title": f"{emoji} {action.get('title') or '할 일'}",
        "body": body,
        "url": f"{config.FRONTEND_URL}/captures/{action['capture_id']}",
        "action_id": action["id"],
    }
