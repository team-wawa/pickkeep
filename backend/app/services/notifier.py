"""알림 문구 만들기와 실제 발송 (웹 푸시, 이메일).

웹 푸시로 보내는 내용(JSON): {"title", "body", "url", "action_id"}
프론트 서비스워커는 이 값으로 알림을 띄우고, 알림을 누르면 url 을 연다.
"""

import json
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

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

# 푸시 서버가 알림을 들고 있을 최대 시간 (휴대폰이 꺼져 있어도 이 안에 켜지면 받음)
PUSH_TTL_SECONDS = 24 * 60 * 60

# 결과
SENT = "sent"
GONE = "gone"  # 구독이 만료됨 → 지워야 함
FAILED = "failed"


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


def send_push(subscription: dict, message: dict) -> str:
    """구독 1개로 웹 푸시. SENT / GONE(만료된 구독) / FAILED."""
    from pywebpush import WebPushException, webpush

    try:
        webpush(
            subscription_info={"endpoint": subscription["endpoint"], "keys": subscription["keys"]},
            data=json.dumps(message, ensure_ascii=False),
            vapid_private_key=config.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": config.VAPID_SUBJECT},
            ttl=PUSH_TTL_SECONDS,
            timeout=10,
        )
        return SENT
    except WebPushException as e:
        status = getattr(e.response, "status_code", None)
        if status in (404, 410):
            return GONE
        print(f"[푸시 실패] {status}: {e}")
        return FAILED
    except Exception as e:
        print(f"[푸시 실패] {e}")
        return FAILED


def send_email(to: str, message: dict) -> str:
    """이메일 1통. SENT / FAILED."""
    mail = EmailMessage()
    mail["Subject"] = message["title"]
    mail["From"] = config.SMTP_FROM
    mail["To"] = to
    lines = [message["title"], message["body"], "", f"열어 보기: {message['url']}"]
    mail.set_content("\n".join(line for line in lines if line is not None))
    try:
        # 465 는 처음부터 암호화(SSL), 그 외(587 등)는 연결 후 STARTTLS
        if config.SMTP_PORT == 465:
            smtp = smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, timeout=10)
        else:
            smtp = smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10)
            smtp.starttls()
        with smtp:
            if config.SMTP_USER:
                smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
            smtp.send_message(mail)
        return SENT
    except Exception as e:
        print(f"[이메일 실패] {e}")
        return FAILED
