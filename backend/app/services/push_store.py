"""웹 푸시 구독(push_subscriptions)과 알림 보낼 행동 조회. 테이블 구조는 docs/db-schema.sql 참고."""

from datetime import datetime, timedelta

from app.services.supabase_client import get_client

# 보낼 시각이 이만큼보다 오래 지난 알림은 보내지 않는다.
# (#76 마이그레이션이 예전 행동에도 notify_at 을 채워서, 없으면 cron 첫 실행 때 지난 일정 알림이 한꺼번에 나감)
MAX_LATE = timedelta(days=1)


# ---------- 구독 ----------


def save_push_subscription(user_id: str, endpoint: str, keys: dict, email: str | None) -> dict:
    """브라우저 구독 저장. 같은 브라우저(endpoint)가 다시 구독하면 그 줄을 이 사용자 것으로 고친다."""
    row = {"user_id": user_id, "endpoint": endpoint, "keys": keys}
    if email is not None:
        row["email"] = email
    response = get_client().table("push_subscriptions").upsert(row, on_conflict="endpoint").execute()
    return (response.data or [row])[0]


def save_email_only(user_id: str, email: str) -> dict:
    """웹 푸시를 못 받는 사람의 이메일. 사용자마다 이메일만 있는 줄은 하나만 둔다."""
    client = get_client()
    found = (
        client.table("push_subscriptions")
        .select("id")
        .eq("user_id", user_id)
        .is_("endpoint", "null")
        .limit(1)
        .execute()
    ).data
    if found:
        response = (
            client.table("push_subscriptions").update({"email": email}).eq("id", found[0]["id"]).execute()
        )
    else:
        response = client.table("push_subscriptions").insert({"user_id": user_id, "email": email}).execute()
    return (response.data or [{"user_id": user_id, "email": email}])[0]


def delete_push_subscription(user_id: str, endpoint: str) -> bool:
    """알림 끄기. 내 구독만 지운다."""
    response = (
        get_client()
        .table("push_subscriptions")
        .delete()
        .eq("user_id", user_id)
        .eq("endpoint", endpoint)
        .execute()
    )
    return bool(response.data)


def delete_subscription_by_id(subscription_id: str) -> None:
    """만료된 구독 정리 (푸시 서버가 404·410 을 돌려준 브라우저)."""
    get_client().table("push_subscriptions").delete().eq("id", subscription_id).execute()


def subscriptions_for_users(user_ids: list[str]) -> list[dict]:
    if not user_ids:
        return []
    response = get_client().table("push_subscriptions").select("*").in_("user_id", user_ids).execute()
    return response.data or []


# ---------- 알림 보낼 행동 ----------


def claim_due_actions(now: datetime) -> list[dict]:
    """보낼 시각이 지났고(최근 하루 안), 아직 안 보냈고, 미완료인 행동을 '보냄'으로 표시하면서 가져온다.

    표시와 조회를 한 번에 해서, 발송 요청이 겹쳐 와도 같은 알림을 두 번 보내지 않는다
    (먼저 표시한 쪽만 행동을 받는다).
    하루보다 오래 지난 알림은 늦게 보내도 소용없어서 건드리지 않는다 (MAX_LATE).
    """
    stamp = now.isoformat()
    response = (
        get_client()
        .table("actions")
        .update({"notified_at": stamp})
        .lte("notify_at", stamp)
        .gte("notify_at", (now - MAX_LATE).isoformat())
        .is_("notified_at", "null")
        .eq("status", "todo")
        .execute()
    )
    return response.data or []
