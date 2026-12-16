"""웹 푸시 구독(push_subscriptions)과 알림 보낼 행동 조회. 테이블 구조는 docs/db-schema.sql 참고."""

from app.services.supabase_client import get_client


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
