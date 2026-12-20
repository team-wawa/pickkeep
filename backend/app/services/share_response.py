"""공유 페이지(GET /share/{token}) 응답 모양. 프론트 api/shares.js 의 getSharedPage() 가 읽는다.

로그인 없이 링크만 알면 누구나 보는 페이지라, 보내는 칸을 여기서 정한다.
- 보냄: 공지 제목·요약, 행동(종류·제목·날짜·메모·실행 버튼·참여 인원·완료한 사람)
- 안 보냄: 원본 이미지, 근거 문장, 주최자, AI 원본, 사용자 id
- 계좌번호 복사 버튼은 공유할 때 "계좌번호도 함께 공유하기"를 고른 경우에만
- 계좌번호를 공유하지 않으면 제목·요약·메모 글 속 계좌번호도 ***로 가린다 (#138)
"""

from datetime import datetime, timezone

from app.services.account_mask import has_account_number, mask_account_numbers


def is_expired(share: dict, now: datetime | None = None) -> bool:
    """만료 시각이 지났으면 True. 만료 시각이 없으면(null) 만료되지 않는다."""
    expires_at = share.get("expires_at")
    if not expires_at:
        return False
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
    now = now or datetime.now(timezone.utc)
    return expires_at <= now


def _is_account(quick: dict) -> bool:
    """계좌번호 복사 버튼. 이름에 "계좌"가 있거나, 이름이 달라도 값에 계좌번호가 들어 있으면 (#143 리뷰)

    예) "계좌번호 복사", "입금처 복사"(값: 농협 352-1234-5678-91). 전화·링크 버튼은 보지 않는다.
    """
    if quick.get("type") != "copy":
        return False
    return "계좌" in (quick.get("label") or "") or has_account_number(quick.get("value"))


def _is_safe(quick: dict) -> bool:
    """링크 버튼은 http/https 주소만 (javascript: 같은 주소가 공유 페이지에서 열리지 않게)."""
    if quick.get("type") != "link":
        return True
    value = (quick.get("value") or "").strip().lower()
    return value.startswith("https://") or value.startswith("http://")


def public_quick_actions(quick_actions: list | None, include_account: bool) -> list[dict]:
    result = []
    for quick in quick_actions or []:
        if not isinstance(quick, dict) or not _is_safe(quick):
            continue
        if _is_account(quick) and not include_account:
            continue
        result.append({"type": quick.get("type"), "label": quick.get("label"), "value": quick.get("value")})
    return result


def _note(action: dict) -> str:
    """카드 아래 한 줄 메모: 장소 · 준비물"""
    parts = []
    if action.get("location"):
        parts.append(action["location"])
    requirements = [r for r in (action.get("requirements") or []) if r]
    if requirements:
        parts.append("준비물: " + ", ".join(requirements))
    return " · ".join(parts)


def _sort_key(action: dict):
    # 날짜 있는 행동을 날짜순으로 먼저, 날짜 없는 행동은 뒤로 (원본 상세와 같은 순서)
    return (action.get("datetime") is None, action.get("datetime") or "")


def to_shared_page(capture: dict, share: dict, checks: list[dict]) -> dict:
    """공지 + 행동 + 완료 체크 → 공유 페이지 응답.

    checks: share_store.list_done_checks() 결과 (완료 상태인 체크만, 먼저 체크한 순서)
    """
    include_account = bool((share.get("include_fields") or {}).get("account"))
    # 계좌번호를 공유하지 않으면 글 속 계좌번호도 가린다 (#138)
    text = (lambda value: value) if include_account else mask_account_numbers
    checked_by: dict[str, list[str]] = {}
    for check in checks:
        checked_by.setdefault(check["action_id"], []).append(check["nickname"])

    actions = []
    for action in sorted(capture.get("actions") or [], key=_sort_key):
        actions.append(
            {
                "id": action["id"],
                "action_type": action.get("action_type"),
                "title": text(action.get("title")),
                "datetime": action.get("datetime"),
                "all_day": bool(action.get("all_day")),
                "note": text(_note(action)),
                "quick_actions": public_quick_actions(action.get("quick_actions"), include_account),
                "capacity": action.get("capacity"),
                "checked_by": checked_by.get(action["id"], []),
            }
        )
    return {
        "title": text(capture.get("title") or ""),
        "summary": text(capture.get("summary") or ""),
        "actions": actions,
    }
