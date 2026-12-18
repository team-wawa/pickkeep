from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.auth import get_user_id
from app.routers.common import db_call, require_user
from app.services import manual_store

router = APIRouter()


@router.get("/places")
def list_places(
    area_tag: Optional[str] = Query(default=None, max_length=50),
    user_id: Optional[str] = Depends(get_user_id),
):
    """저장 장소 목록 (장소 탭, 약속 등록의 동네 추천). 최근 것부터. ?area_tag=성수 면 그 동네만.

    응답 [{id, title, summary, area_tag, created_at}]. 동네별로 묶는 건 화면에서 한다.
    """
    uid = require_user(user_id)
    rows = db_call("저장 장소 조회", manual_store.list_places, uid, area_tag)
    return [
        {
            "id": r["id"],
            "title": r.get("title") or "",
            "summary": r.get("summary") or "",
            "area_tag": r.get("area_tag"),
            "created_at": r.get("created_at"),
        }
        for r in rows
    ]
