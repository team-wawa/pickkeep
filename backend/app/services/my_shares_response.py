"""내가 공유 중인 공지 목록(GET /shares) 응답 모양. 프론트 api/shares.js 의 getMyShares() 가 읽는다."""

from datetime import datetime, timedelta, timezone

from app.services.share_token import share_url

KST = timezone(timedelta(hours=9))


def _parse(value) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _sort_key(action: dict):
    # 날짜 있는 행동을 날짜순으로 먼저, 날짜 없는 행동은 뒤로 (원본 상세·공유 페이지와 같은 순서)
    return (action.get("datetime") is None, action.get("datetime") or "")


def _not_past(action: dict, now: datetime) -> bool:
    """기한이 아직 안 지났는지.

    종일 일정은 그날 0시로 저장되므로 시각이 아니라 한국 날짜로 비교한다 (오늘이 기한이면 아직 안 지남).
    docs/ai-output-format.md 의 "종일 일정은 오늘 것을 지난 것으로 보지 않는다"와 같은 규칙.
    """
    when = _parse(action.get("datetime"))
    if when is None:
        return False
    if action.get("all_day"):
        return when.astimezone(KST).date() >= now.astimezone(KST).date()
    return when >= now


def next_action(actions: list[dict], now: datetime) -> dict | None:
    """다음 기한: 아직 안 한(todo) 행동 중 기한이 지나지 않은 가장 빠른 것. 없으면 None."""
    upcoming = [a for a in actions if a.get("status") != "done" and _not_past(a, now)]
    if not upcoming:
        return None
    first = min(upcoming, key=lambda a: _parse(a["datetime"]))
    return {"id": first["id"], "title": first.get("title"), "datetime": first["datetime"], "all_day": bool(first.get("all_day"))}


def to_my_shares(shares: list[dict], checks: list[dict], now: datetime | None = None) -> list[dict]:
    """공유 링크 목록 + 완료 체크 → 응답. 순서는 shares 그대로 (DB가 최근 공유 순으로 줌).

    checks: share_store.list_done_checks_for_shares() 결과 [{share_id, action_id}]
    """
    now = now or datetime.now(timezone.utc)
    done_count: dict[tuple[str, str], int] = {}
    for check in checks:
        key = (check["share_id"], check["action_id"])
        done_count[key] = done_count.get(key, 0) + 1

    result = []
    for share in shares:
        capture = share.get("captures") or {}
        actions = sorted(capture.get("actions") or [], key=_sort_key)
        result.append(
            {
                "capture_id": share["capture_id"],
                "title": capture.get("title") or "",
                "url": share_url(share["token"]),
                "shared_at": share.get("created_at"),
                "next_action": next_action(actions, now),
                "actions": [
                    {
                        "action_id": a["id"],
                        "title": a.get("title"),
                        "done": done_count.get((share["id"], a["id"]), 0),
                        "capacity": a.get("capacity"),
                    }
                    for a in actions
                ],
            }
        )
    return result
