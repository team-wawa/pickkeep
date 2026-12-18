import secrets
from typing import Optional

from fastapi import APIRouter, Header, HTTPException

from app import config
from app.services.reminders import send_due_reminders

router = APIRouter()


@router.post("/reminders/send")
def send_reminders(x_reminder_secret: Optional[str] = Header(default=None)):
    """pg_cron 이 1분마다 부른다. 보낼 시각이 지난 행동을 웹 푸시(안 되면 이메일)로 보낸다.

    로그인 대신 X-Reminder-Secret 헤더의 비밀 값으로 확인한다 (docs/migrations/2026-12-18_reminder_cron.sql).
    """
    if not config.REMINDER_SECRET:
        raise HTTPException(503, "서버에 REMINDER_SECRET 설정이 없어요.")
    if not x_reminder_secret or not secrets.compare_digest(x_reminder_secret, config.REMINDER_SECRET):
        raise HTTPException(401, "비밀 값이 맞지 않아요.")
    if not config.USE_DB:
        raise HTTPException(503, "서버에 DB 설정이 없어요.")
    # 보낼 방법이 하나도 없으면 행동을 '보냄'으로 표시하지 않는다 (설정 후 다시 보낼 수 있게)
    if not (config.USE_PUSH or config.USE_EMAIL):
        raise HTTPException(503, "웹 푸시·이메일 설정이 없어 보낼 수 없어요.")

    try:
        return send_due_reminders()
    except Exception as e:
        print(f"[알림 발송 오류] {e}")
        raise HTTPException(500, "알림을 보내지 못했어요.")
