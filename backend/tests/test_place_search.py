"""근처 맛집·카페 검색 테스트 (GET /places/nearby, app/services/place_search.py).
카카오를 실제로 부르지 않는다. urlopen 을 가짜로 바꿔 응답·오류를 흉내 낸다.
backend 폴더에서: python -m unittest discover -s tests"""

import io
import json
import unittest
import urllib.error
import urllib.parse
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import config
from app.auth import get_user_id
from app.main import app
from app.services import place_search

KAKAO_BODY = {
    "meta": {"total_count": 2, "pageable_count": 2, "is_end": True},
    "documents": [
        {
            "id": "111",
            "place_name": "성수 파스타집",
            "category_name": "음식점 > 양식 > 이탈리안",
            "category_group_code": "FD6",
            "address_name": "서울 성동구 성수동2가 1-1",
            "road_address_name": "서울 성동구 연무장길 1",
            "place_url": "http://place.map.kakao.com/111",
        },
        {
            "id": "222",
            "place_name": "성수 국밥",
            "category_name": "",
            "address_name": "서울 성동구 성수동1가 2-2",
            "road_address_name": "",
            "place_url": "",
        },
    ],
}


class FakeResponse(io.BytesIO):
    """urlopen 이 돌려주는 응답 흉내 (with 문으로 쓰고 read() 로 읽는다)."""

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def fake_urlopen(body):
    """body(dict)를 돌려주는 가짜 urlopen. 부른 요청은 calls 에 쌓인다."""
    calls = []

    def urlopen(request, timeout=None):
        calls.append((request, timeout))
        return FakeResponse(json.dumps(body).encode("utf-8"))

    urlopen.calls = calls
    return urlopen


class SearchNearbyTest(unittest.TestCase):
    def setUp(self):
        p = patch.object(config, "KAKAO_REST_API_KEY", "test-key")
        p.start()
        self.addCleanup(p.stop)

    def test_카카오_응답을_화면_모양으로_바꾼다(self):
        with patch("urllib.request.urlopen", fake_urlopen(KAKAO_BODY)):
            places = place_search.search_nearby("성수", "food")
        self.assertEqual(
            places[0],
            {
                "id": "111",
                "name": "성수 파스타집",
                "category": "이탈리안",
                "address": "서울 성동구 연무장길 1",
                "url": "https://place.map.kakao.com/111",
            },
        )

    def test_도로명이_없으면_지번_주소(self):
        with patch("urllib.request.urlopen", fake_urlopen(KAKAO_BODY)):
            places = place_search.search_nearby("성수", "food")
        self.assertEqual(places[1]["address"], "서울 성동구 성수동1가 2-2")
        self.assertEqual(places[1]["category"], "")
        self.assertEqual(places[1]["url"], "")

    def test_검색어와_카테고리와_키를_보낸다(self):
        urlopen = fake_urlopen(KAKAO_BODY)
        with patch("urllib.request.urlopen", urlopen):
            place_search.search_nearby("성수역", "cafe")
        request, timeout = urlopen.calls[0]
        query = urllib.parse.parse_qs(urllib.parse.urlparse(request.full_url).query)
        self.assertEqual(query["query"], ["성수역 카페"])
        self.assertEqual(query["category_group_code"], ["CE7"])
        self.assertEqual(request.get_header("Authorization"), "KakaoAK test-key")
        self.assertEqual(timeout, place_search.TIMEOUT_SECONDS)

    def test_결과가_없으면_빈_목록(self):
        with patch("urllib.request.urlopen", fake_urlopen({"documents": []})):
            self.assertEqual(place_search.search_nearby("없는동네", "food"), [])

    def test_카카오가_오류를_주면_PlaceSearchError(self):
        def urlopen(request, timeout=None):
            raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", None, None)

        with patch("urllib.request.urlopen", urlopen):
            with self.assertRaises(place_search.PlaceSearchError):
                place_search.search_nearby("성수", "food")

    def test_연결이_안_되면_PlaceSearchError(self):
        def urlopen(request, timeout=None):
            raise urllib.error.URLError("연결 실패")

        with patch("urllib.request.urlopen", urlopen):
            with self.assertRaises(place_search.PlaceSearchError):
                place_search.search_nearby("성수", "food")


class NearbyApiTest(unittest.TestCase):
    use_search = True

    def setUp(self):
        self.found = [{"id": "111", "name": "성수 파스타집", "category": "이탈리안", "address": "", "url": ""}]
        self.calls = []
        self.fail = False

        def search(area, kind):
            self.calls.append((area, kind))
            if self.fail:
                raise place_search.PlaceSearchError("카카오 응답 401: 비밀 내용")
            return self.found

        patches = [
            patch.object(place_search, "search_nearby", search),
            patch.object(config, "USE_PLACE_SEARCH", self.use_search),
            patch.object(config, "USE_DB", True),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        app.dependency_overrides[get_user_id] = lambda: "user-1"
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(app)

    def test_근처_맛집(self):
        res = self.client.get("/places/nearby", params={"area": "성수"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"enabled": True, "places": self.found})
        self.assertEqual(self.calls, [("성수", "food")])

    def test_카페로_찾기(self):
        self.client.get("/places/nearby", params={"area": " 성수 ", "kind": "cafe"})
        self.assertEqual(self.calls, [("성수", "cafe")])

    def test_모르는_종류는_400(self):
        res = self.client.get("/places/nearby", params={"area": "성수", "kind": "bar"})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.calls, [])

    def test_동네가_없거나_비면_오류(self):
        self.assertEqual(self.client.get("/places/nearby").status_code, 422)
        self.assertEqual(self.client.get("/places/nearby", params={"area": "  "}).status_code, 400)
        self.assertEqual(self.client.get("/places/nearby", params={"area": "가" * 51}).status_code, 422)

    def test_카카오_오류는_502이고_내부_내용은_숨긴다(self):
        self.fail = True
        res = self.client.get("/places/nearby", params={"area": "성수"})
        self.assertEqual(res.status_code, 502)
        self.assertNotIn("비밀", res.json()["detail"])

    def test_로그인_토큰이_없으면_401(self):
        app.dependency_overrides.clear()
        res = self.client.get("/places/nearby", params={"area": "성수"})
        self.assertEqual(res.status_code, 401)
        self.assertEqual(self.calls, [])


class NearbyApiOffTest(NearbyApiTest):
    """서버에 카카오 키가 없을 때: 카카오를 부르지 않고 꺼짐으로 답한다."""

    use_search = False

    def test_근처_맛집(self):
        res = self.client.get("/places/nearby", params={"area": "성수"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"enabled": False, "places": []})
        self.assertEqual(self.calls, [])

    def test_카페로_찾기(self):
        self.client.get("/places/nearby", params={"area": "성수", "kind": "cafe"})
        self.assertEqual(self.calls, [])

    def test_카카오_오류는_502이고_내부_내용은_숨긴다(self):
        self.fail = True
        res = self.client.get("/places/nearby", params={"area": "성수"})
        self.assertEqual(res.status_code, 200)


if __name__ == "__main__":
    unittest.main()
