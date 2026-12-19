"""1분마다 부르는 알림 발송. POST /reminders/send 가 이 함수를 부른다.

1. 보낼 시각이 지난 행동을 '보냄'으로 표시하면서 가져온다 (겹쳐 불려도 한 번만 보냄)
2. 사용자별 구독을 찾아 웹 푸시로 보낸다. 만료된 구독은 지운다
3. 웹 푸시가 한 곳도 안 됐고 이메일이 있으면 이메일로 보낸다
"""

from datetime import datetime, timedelta, timezone

from app import config
from app.services import notifier, push_store

KST = timezone(timedelta(hours=9))


def send_due_reminders(now: datetime | None = None) -> dict:
    now = now or datetime.now(KST)
    actions = push_store.claim_due_actions(now)
    summary = {"due": len(actions), "pushed": 0, "emailed": 0, "undelivered": 0, "expired_subscriptions": 0}
    if not actions:
        return summary

    subs_by_user: dict[str, list[dict]] = {}
    for sub in push_store.subscriptions_for_users(sorted({a["user_id"] for a in actions if a.get("user_id")})):
        subs_by_user.setdefault(sub["user_id"], []).append(sub)

    gone: set[str] = set()
    for action in actions:
        message = notifier.build_message(action)
        subs = subs_by_user.get(action.get("user_id"), [])

        pushed = False
        if config.USE_PUSH:
            for sub in subs:
                if not sub.get("endpoint") or sub["id"] in gone:
                    continue
                result = notifier.send_push(sub, message)
                if result == notifier.SENT:
                    pushed = True
                elif result == notifier.GONE:
                    gone.add(sub["id"])

        emailed = False
        if not pushed and config.USE_EMAIL:
            # 같은 주소로 여러 번 보내지 않게 주소를 모아서 한 번씩
            for email in sorted({s["email"] for s in subs if s.get("email")}):
                if notifier.send_email(email, message) == notifier.SENT:
                    emailed = True

        if pushed:
            summary["pushed"] += 1
        elif emailed:
            summary["emailed"] += 1
        else:
            summary["undelivered"] += 1

    for sub_id in gone:
        try:
            push_store.delete_subscription_by_id(sub_id)
        except Exception as e:
            print(f"[만료 구독 삭제 실패] {sub_id}: {e}")
    summary["expired_subscriptions"] = len(gone)
    return summary
