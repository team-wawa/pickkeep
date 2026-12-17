"""공유받은 사람이 쓰는 API. 로그인 없이 링크 토큰만으로 접근한다 (PRD 12장 "링크 토큰")."""

from fastapi import APIRouter, HTTPException

from app import config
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
