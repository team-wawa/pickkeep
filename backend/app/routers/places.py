from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app import config
from app.auth import get_user_id
from app.routers.common import db_call, require_user
from app.services import manual_store, place_search
from app.services.area import area_key

router = APIRouter()


def _location(row: dict) -> str | None:
    """장소의 주소: 방문(visit) 행동의 location, 없으면 다른 행동의 location. 없으면 None."""
    actions = row.get("actions") or []
    visits = [a for a in actions if a.get("action_type") == "visit"]
    for action in visits + actions:
        if (action.get("location") or "").strip():
            return action["location"].strip()
    return None


@router.get("/places")
def list_places(
    area_tag: Optional[str] = Query(default=None, max_length=50),
    user_id: Optional[str] = Depends(get_user_id),
):
    """저장 장소 목록 (장소 탭, 약속 등록의 동네 추천). 최근 것부터. ?area_tag=성수 면 그 동네만.

    응답 [{id, title, summary, area_tag, area_key, location, created_at}]. 동네별로 묶는 건 화면에서 한다.
    - location: 주소 (방문 행동의 location). 없으면 null
    - area_key: 비교용 동네. "성수동"·"성수역"·"성수"는 모두 "성수" (app/services/area.py)
    - ?area_tag= 도 area_key 로 비교한다 (성수동으로 찾아도 성수 장소가 나옴)
    """
    uid = require_user(user_id)
    rows = db_call("저장 장소 조회", manual_store.list_places, uid)
    wanted = area_key(area_tag)
    places = [
        {
            "id": r["id"],
            "title": r.get("title") or "",
            "summary": r.get("summary") or "",
            "area_tag": r.get("area_tag"),
            "area_key": area_key(r.get("area_tag")),
            "location": _location(r),
            "created_at": r.get("created_at"),
        }
        for r in rows
    ]
    if wanted:
        places = [p for p in places if p["area_key"] == wanted]
    return places


@router.get("/places/nearby")
def nearby_places(
    area: str = Query(min_length=1, max_length=50),
    kind: str = Query(default="food"),
    user_id: Optional[str] = Depends(get_user_id),
):
    """동네 근처 맛집·카페 찾기 (약속 상세·약속 저장 뒤의 "근처에서 새로 찾기"). 카카오 로컬 API 를 대신 부른다.

    - ?area=성수 (동네 이름), ?kind=food(맛집, 기본값) | cafe(카페)
    - 응답 {enabled, places: [{id, name, category, address, url}]}
    - 서버에 KAKAO_REST_API_KEY 가 없으면 카카오를 부르지 않고 {enabled: false, places: []}.
      화면은 이때 카카오맵 검색 링크만 보여 준다
    - 로그인 토큰은 확인하지만(아무나 우리 키로 검색하지 못하게) 사용자 데이터는 읽지 않는다
    """
    if kind not in place_search.KINDS:
        raise HTTPException(400, "kind 는 food 또는 cafe 여야 해요.")
    area = area.strip()
    if not area:
        raise HTTPException(400, "동네 이름이 비어 있어요.")
    if not config.USE_PLACE_SEARCH:
        return {"enabled": False, "places": []}
    try:
        places = place_search.search_nearby(area, kind)
    except place_search.PlaceSearchError as e:
        print(f"[장소 검색 오류] {e}")
        raise HTTPException(502, "근처 장소를 찾지 못했어요. 잠시 후 다시 시도해 주세요.")
    return {"enabled": True, "places": places}
