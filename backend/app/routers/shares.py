from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_user_id
from app.request_schemas import ShareCreate
from app.routers.common import db_call, require_user
from app.services import capture_store, share_store
from app.services.my_shares_response import to_my_shares
from app.services.share_token import new_token, share_url

router = APIRouter()


def _require_my_capture(uid: str, capture_id: str) -> None:
    """내 원본이 아니면(없거나 남의 것) 404."""
    if not db_call("원본 확인", capture_store.capture_exists, uid, capture_id):
        raise HTTPException(404, "원본을 찾을 수 없어요.")


def _share_response(share: dict) -> dict:
    """공유 링크 응답. 프론트 api/shareStatus.js 의 createShare() 가 url 을 읽는다."""
    fields = share.get("include_fields") or {}
    return {"url": share_url(share["token"]), "include_account": bool(fields.get("account"))}


@router.post("/captures/{capture_id}/share")
def create_share(
    capture_id: UUID,
    body: ShareCreate,
    user_id: Optional[str] = Depends(get_user_id),
):
    """공유 링크 만들기. 예) {"include_account": true} → {"url": ".../s/토큰", "include_account": true}

    이미 공유한 공지면 링크(토큰)는 그대로 두고 공유 항목만 바꾼다 (단톡방에 보낸 링크가 끊기지 않게).
    """
    uid = require_user(user_id)
    cid = str(capture_id)
    _require_my_capture(uid, cid)
    fields = body.include_fields()

    share = db_call("공유 링크 조회", share_store.get_share_for_capture, uid, cid)
    if share is None:
        row = {"capture_id": cid, "user_id": uid, "token": new_token(), "include_fields": fields}
        share = db_call("공유 링크 생성", share_store.insert_share, row)
    else:
        updated = db_call("공유 설정 변경", share_store.update_share_fields, uid, share["id"], fields)
        share = updated or {**share, "include_fields": fields}
    return _share_response(share)


@router.get("/captures/{capture_id}/share")
def get_share_status(capture_id: UUID, user_id: Optional[str] = Depends(get_user_id)):
    """현황판 (원본 상세의 "공유 중"). 응답 {url, include_account, checks: [{action_id, nickname}]}

    checks 는 지금 완료 상태인 체크만 (체크를 푼 사람은 빠짐), 먼저 체크한 순서.
    아직 공유하지 않은 공지면 404 → 프론트는 "공유 안 함"으로 보여 준다.
    """
    uid = require_user(user_id)
    cid = str(capture_id)
    _require_my_capture(uid, cid)

    share = db_call("공유 링크 조회", share_store.get_share_for_capture, uid, cid)
    if share is None:
        raise HTTPException(404, "아직 공유하지 않은 공지예요.")
    checks = db_call("공유 현황 조회", share_store.list_done_checks, share["id"])
    return {
        **_share_response(share),
        "checks": [{"action_id": c["action_id"], "nickname": c["nickname"]} for c in checks],
    }


@router.get("/shares")
def list_my_shares(user_id: Optional[str] = Depends(get_user_id)):
    """내가 공유 중인 공지 목록 (홈 "공유 중인 공지"). 최근에 공유한 공지부터.

    공지마다 {capture_id, title, url, shared_at, next_action, actions: [{action_id, title, done, capacity}]}
    """
    uid = require_user(user_id)
    shares = db_call("공유 목록 조회", share_store.list_my_shares, uid)
    checks = db_call("완료 체크 조회", share_store.list_done_checks_for_shares, [s["id"] for s in shares])
    return to_my_shares(shares, checks)
