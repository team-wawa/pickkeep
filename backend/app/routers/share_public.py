"""공유받은 사람이 쓰는 API. 로그인 없이 링크 토큰만으로 접근한다 (PRD 12장 "링크 토큰")."""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app import config
from app.request_schemas import ShareCheck
from app.routers.common import db_call
from app.services import share_store
from app.services.share_response import is_expired, to_shared_page

router = APIRouter()

# share_token.new_token() 은 22글자. 너무 긴 값은 DB에 물어보지 않고 404
MAX_TOKEN_LENGTH = 64


def _open_share(token: str) -> dict:
    """링크 토큰으로 공유 링크를 연다. 없으면 404, 만료됐으면 410 (프론트는 둘 다 "열 수 없는 링크")."""
    if not config.USE_DB:
        raise HTTPException(503, "서버에 DB 설정이 없어 쓸 수 없어요. (backend/.env 확인)")
    if not token or len(token) > MAX_TOKEN_LENGTH:
        raise HTTPException(404, "공유 링크를 찾을 수 없어요.")
    share = db_call("공유 링크 조회", share_store.get_share_by_token, token)
    if share is None:
        raise HTTPException(404, "공유 링크를 찾을 수 없어요.")
    if is_expired(share):
        raise HTTPException(410, "공유 기간이 끝난 링크예요.")
    return share


@router.get("/share/{token}")
def get_shared_page(token: str):
    """공유 페이지 내용 + 행동별 완료한 사람. 응답 모양은 app/services/share_response.py"""
    share = _open_share(token)
    capture = db_call("공지 조회", share_store.get_shared_capture, share["capture_id"])
    if capture is None:
        raise HTTPException(404, "공유 링크를 찾을 수 없어요.")
    checks = db_call("완료 체크 조회", share_store.list_done_checks, share["id"])
    return to_shared_page(capture, share, checks)


@router.post("/share/{token}/check")
def check_action(token: str, body: ShareCheck):
    """닉네임으로 행동 1개 완료 체크 / 해제. 예) {"action_id": "...", "nickname": "지민", "done": true}

    응답 {action_id, nickname, done, checked_by}: checked_by 는 이 행동을 완료한 사람 (먼저 체크한 순서).
    참여 가능 인원(capacity)이 다 찼으면 새로 체크할 수 없다 (409). 이미 체크한 사람이 다시 누르거나 푸는 건 된다.
    """
    share = _open_share(token)
    action_id = str(body.action_id)
    action = db_call("행동 확인", share_store.get_action_in_capture, share["capture_id"], action_id)
    if action is None:
        raise HTTPException(404, "이 공지에 없는 할 일이에요.")

    checks = db_call("완료 체크 조회", share_store.list_done_checks, share["id"])
    names = [c["nickname"] for c in checks if c["action_id"] == action_id]
    already = body.nickname in names
    capacity = action.get("capacity")
    if body.done and not already and capacity and len(names) >= capacity:
        raise HTTPException(409, f"참여 인원({capacity}명)이 다 찼어요.")

    now = datetime.now(timezone.utc).isoformat()
    db_call("완료 체크 저장", share_store.save_check, share["id"], action_id, body.nickname, body.done, now)

    if body.done and not already:
        names.append(body.nickname)
    elif not body.done:
        names = [n for n in names if n != body.nickname]
    return {"action_id": action_id, "nickname": body.nickname, "done": body.done, "checked_by": names}
