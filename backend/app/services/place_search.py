"""근처 맛집·카페 검색 (#165). 카카오 로컬 API "키워드로 장소 검색"을 부른다.

- 문서: https://developers.kakao.com/docs/latest/ko/local/dev-guide (키워드로 장소 검색)
- 키(KAKAO_REST_API_KEY)는 서버에만 둔다. 프론트는 우리 서버(GET /places/nearby)를 부른다.
- 지금은 좌표가 아니라 **동네 이름**으로 찾는다 ("성수 맛집"). 카카오가 검색어에서 지역을 알아서 읽는다.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

from app import config

KAKAO_URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
TIMEOUT_SECONDS = 5
DEFAULT_SIZE = 5  # 한 번에 보여 줄 장소 수

# 찾을 종류 → (검색어에 붙일 말, 카카오 카테고리 그룹 코드). FD6 음식점, CE7 카페
KINDS = {
    "food": ("맛집", "FD6"),
    "cafe": ("카페", "CE7"),
}


class PlaceSearchError(Exception):
    """카카오 검색이 실패했다 (연결 실패, 키가 틀림, 한도 초과 등)."""


def search_nearby(area: str, kind: str, size: int = DEFAULT_SIZE) -> list[dict]:
    """동네 이름으로 근처 장소를 찾아 [{id, name, category, address, url}] 로 돌려준다.

    kind 는 KINDS 의 키("food", "cafe"). 실패하면 PlaceSearchError.
    """
    word, group_code = KINDS[kind]
    params = urllib.parse.urlencode(
        {"query": f"{area} {word}", "category_group_code": group_code, "size": size}
    )
    request = urllib.request.Request(
        f"{KAKAO_URL}?{params}",
        headers={"Authorization": f"KakaoAK {config.KAKAO_REST_API_KEY}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise PlaceSearchError(f"카카오 응답 {e.code}") from e
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise PlaceSearchError(f"카카오 연결 실패: {e}") from e

    return [to_place(doc) for doc in body.get("documents") or []]


def to_place(doc: dict) -> dict:
    """카카오 응답 1건 → 화면에서 쓰는 모양."""
    return {
        "id": str(doc.get("id") or ""),
        "name": (doc.get("place_name") or "").strip(),
        "category": _last_category(doc.get("category_name")),
        # 도로명 주소가 있으면 도로명, 없으면 지번 주소
        "address": (doc.get("road_address_name") or doc.get("address_name") or "").strip(),
        "url": _https(doc.get("place_url")),
    }


def _last_category(name: str | None) -> str:
    """ "음식점 > 양식 > 이탈리안" → "이탈리안". 비어 있으면 빈 문자열."""
    parts = [p.strip() for p in (name or "").split(">") if p.strip()]
    return parts[-1] if parts else ""


def _https(url: str | None) -> str:
    """카카오가 주는 장소 주소는 http:// 라서 https:// 로 바꾼다."""
    url = (url or "").strip()
    if url.startswith("http://"):
        return "https://" + url[len("http://"):]
    return url
