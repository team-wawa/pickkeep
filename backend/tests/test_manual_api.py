"""저장 장소·약속 등록·직접 입력 API 테스트 (GET /places, POST /appointments, POST /captures/manual).
DB 함수(manual_store)를 메모리 가짜로 바꾸고, 실제 HTTP 요청처럼 TestClient 로 부른다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import config
from app.auth import get_user_id
from app.main import app
from app.services import manual_store

ME = "user-1"


class FakeStore:
    def __init__(self):
        self.places = [
            {
                "id": "p1",
                "user_id": ME,
                "title": "성수 카페",
                "summary": None,
                "area_tag": "성수동",
                "created_at": "2026-12-16",
                "actions": [{"action_type": "visit", "location": "서울 성동구 연무장길 1"}],
            },
            {
                "id": "p2",
                "user_id": ME,
                "title": "망원 빵집",
                "summary": "소금빵",
                "area_tag": "망원",
                "created_at": "2026-12-15",
                "actions": [],
            },
        ]
        self.saved = []
        self.fail = False

    def list_places(self, uid, area_tag=None):
        if self.fail:
            raise RuntimeError("DB 연결 실패: 비밀 내용")
        return [p for p in self.places if p["user_id"] == uid]

    def save_capture_with_actions(self, capture, actions):
        if self.fail:
            raise RuntimeError("DB 연결 실패: 비밀 내용")
        self.saved.append((capture, actions))
        return [{"id": f"a{i}", "status": "todo", "notify_at": None, **a} for i, a in enumerate(actions)]


class ManualApiTestBase(unittest.TestCase):
    use_db = True

    def setUp(self):
        self.store = FakeStore()
        self.patches = [
            patch.object(manual_store, "list_places", self.store.list_places),
            patch.object(manual_store, "save_capture_with_actions", self.store.save_capture_with_actions),
            patch.object(config, "USE_DB", self.use_db),
        ]
        for p in self.patches:
            p.start()
        app.dependency_overrides[get_user_id] = lambda: ME
        self.client = TestClient(app)

    def tearDown(self):
        for p in self.patches:
            p.stop()
        app.dependency_overrides.clear()


class PlacesTest(ManualApiTestBase):
    def test_저장_장소_목록(self):
        res = self.client.get("/places")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([p["id"] for p in res.json()], ["p1", "p2"])
        self.assertEqual(
            res.json()[0],
            {
                "id": "p1",
                "title": "성수 카페",
                "summary": "",
                "area_tag": "성수동",
                "area_key": "성수",
                "location": "서울 성동구 연무장길 1",
                "created_at": "2026-12-16",
            },
        )

    def test_주소가_없으면_null(self):
        res = self.client.get("/places")
        self.assertIsNone(res.json()[1]["location"])

    def test_동네로_거르기(self):
        res = self.client.get("/places", params={"area_tag": "망원"})
        self.assertEqual([p["id"] for p in res.json()], ["p2"])

    def test_동네는_성수동과_성수역도_같은_동네(self):
        for area in ["성수", "성수동", "성수역"]:
            with self.subTest(area=area):
                res = self.client.get("/places", params={"area_tag": area})
                self.assertEqual([p["id"] for p in res.json()], ["p1"])

    def test_DB_오류는_500이고_내부_내용은_숨긴다(self):
        self.store.fail = True
        res = self.client.get("/places")
        self.assertEqual(res.status_code, 500)
        self.assertNotIn("비밀 내용", res.text)


class AppointmentTest(ManualApiTestBase):
    BODY = {"title": "지민이랑 저녁", "datetime": "2026-12-20T09:00:00.000Z", "all_day": False, "area_tag": "성수"}

    def test_약속_등록(self):
        res = self.client.post("/appointments", json=self.BODY)
        self.assertEqual(res.status_code, 201)
        body = res.json()
        capture, actions = self.store.saved[0]
        self.assertEqual(body["capture_id"], capture["id"])
        self.assertEqual((capture["input_type"], capture["area_tag"], capture["user_id"]), ("manual", "성수", ME))
        self.assertEqual(body["actions"][0]["action_type"], "appointment")
        self.assertEqual(body["actions"][0]["title"], "지민이랑 저녁")
        self.assertEqual(actions[0]["lead_time_minutes"], 120)

    def test_시간대_없는_날짜는_한국_시간(self):
        self.client.post("/appointments", json={**self.BODY, "datetime": "2026-12-20T18:00:00"})
        self.assertEqual(self.store.saved[0][1][0]["datetime"], "2026-12-20T18:00:00+09:00")

    def test_잘못된_요청은_422(self):
        cases = [
            {**self.BODY, "title": ""},
            {k: v for k, v in self.BODY.items() if k != "datetime"},
            {**self.BODY, "datetime": "내일"},
            {**self.BODY, "extra": 1},
        ]
        for body in cases:
            with self.subTest(body=body):
                self.assertEqual(self.client.post("/appointments", json=body).status_code, 422)
        self.assertEqual(self.store.saved, [])


class ManualCaptureTest(ManualApiTestBase):
    BODY = {
        "image_path": "someone-else.png",
        "category": "notice",
        "title": "겨울 캠프 공지",
        "description": "참가 신청과 입금 안내",
        "actions": [
            {"title": "참가비 입금", "action_type": "payment", "datetime": "2026-12-12T14:59:00.000Z", "all_day": True},
            {"title": "준비물 챙기기", "action_type": "other", "datetime": None, "all_day": False},
        ],
    }

    def test_직접_입력_저장(self):
        res = self.client.post("/captures/manual", json=self.BODY)
        self.assertEqual(res.status_code, 201)
        capture, actions = self.store.saved[0]
        self.assertEqual(res.json()["capture_id"], capture["id"])
        self.assertEqual([a["title"] for a in res.json()["actions"]], ["참가비 입금", "준비물 챙기기"])
        self.assertEqual((capture["category"], capture["summary"]), ("notice", "참가 신청과 입금 안내"))

    def test_공지는_보낸_곳과_같이_저장(self):
        self.client.post("/captures/manual", json={**self.BODY, "organizer": "컴퓨터공학과 학생회"})
        self.assertEqual(self.store.saved[0][0]["organizer"], "컴퓨터공학과 학생회")

    def test_보낸_image_path는_저장하지_않는다(self):
        self.client.post("/captures/manual", json=self.BODY)
        self.assertNotIn("image_path", self.store.saved[0][0])

    def test_할_일_없이도_저장(self):
        res = self.client.post("/captures/manual", json={"title": "메모"})
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["actions"], [])

    def test_장소는_동네·위치와_같이_저장(self):
        body = {
            "category": "place",
            "title": "성수 소금빵집",
            "area_tag": "성수",
            "actions": [{"title": "성수 소금빵집 가보기", "action_type": "visit", "location": "성수동 1가"}],
        }
        self.assertEqual(self.client.post("/captures/manual", json=body).status_code, 201)
        capture, actions = self.store.saved[0]
        self.assertEqual((capture["area_tag"], actions[0]["location"]), ("성수", "성수동 1가"))

    def test_기프티콘은_사용처·쿠폰_번호와_같이_저장(self):
        quick = {"type": "copy", "label": "쿠폰 번호 복사", "value": "1234 5678"}
        body = {
            "category": "gifticon",
            "title": "아메리카노",
            "actions": [
                {
                    "title": "쿠폰 사용하기",
                    "action_type": "expiry",
                    "datetime": "2027-01-31T15:00:00.000Z",
                    "all_day": True,
                    "location": "스타벅스",
                    "quick_actions": [quick],
                }
            ],
        }
        self.assertEqual(self.client.post("/captures/manual", json=body).status_code, 201)
        action = self.store.saved[0][1][0]
        self.assertEqual((action["location"], action["quick_actions"]), ("스타벅스", [quick]))

    def test_잘못된_요청은_422(self):
        cases = [
            {**self.BODY, "area_tag": "가" * 51},
            {**self.BODY, "organizer": "가" * 101},
            {**self.BODY, "actions": [{"title": "x", "quick_actions": [{"type": "sms", "label": "a", "value": "b"}]}]},
            {**self.BODY, "category": "news"},
            {**self.BODY, "title": ""},
            {**self.BODY, "actions": [{"title": "x", "action_type": "party"}]},
            {**self.BODY, "actions": [{"title": f"할 일 {i}"} for i in range(21)]},
        ]
        for body in cases:
            with self.subTest(body=str(body)[:60]):
                self.assertEqual(self.client.post("/captures/manual", json=body).status_code, 422)
        self.assertEqual(self.store.saved, [])

    def test_원본_상세_주소와_겹치지_않는다(self):
        # POST /captures/manual 이 /captures/{id} 로 잘못 가지 않는지
        self.assertEqual(self.client.post("/captures/manual", json={"title": "메모"}).status_code, 201)


class NoDbTest(ManualApiTestBase):
    use_db = False

    def test_DB_설정이_없으면_503(self):
        self.assertEqual(self.client.get("/places").status_code, 503)
        self.assertEqual(self.client.post("/appointments", json=AppointmentTest.BODY).status_code, 503)
        self.assertEqual(self.client.post("/captures/manual", json={"title": "메모"}).status_code, 503)


if __name__ == "__main__":
    unittest.main()
