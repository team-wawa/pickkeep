"""내가 공유 중인 공지 목록 API 테스트 (GET /shares, app/routers/shares.py).
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import config
from app.auth import get_user_id
from app.main import app
from app.services import share_store

ME = "user-1"


class FakeDB:
    def __init__(self):
        self.shares = {
            ME: [
                {
                    "id": "s1",
                    "capture_id": "c1",
                    "token": "tok1",
                    "created_at": "2026-12-16T10:00:00+00:00",
                    "captures": {
                        "title": "겨울 캠프 공지",
                        "actions": [
                            {
                                "id": "a1",
                                "title": "참가비 입금하기",
                                "datetime": "2099-12-12T14:59:00+00:00",
                                "all_day": True,
                                "status": "todo",
                                "capacity": 30,
                            }
                        ],
                    },
                }
            ]
        }
        self.asked_share_ids = []
        self.fail = False

    def list_my_shares(self, uid):
        if self.fail:
            raise RuntimeError("DB 연결 실패: 비밀 내용")
        return self.shares.get(uid, [])

    def list_done_checks_for_shares(self, share_ids):
        self.asked_share_ids.append(share_ids)
        return [{"share_id": "s1", "action_id": "a1"}] if "s1" in share_ids else []


class MySharesApiTest(unittest.TestCase):
    use_db = True
    user = ME

    def setUp(self):
        self.db = FakeDB()
        self.patches = [
            patch.object(share_store, "list_my_shares", self.db.list_my_shares),
            patch.object(share_store, "list_done_checks_for_shares", self.db.list_done_checks_for_shares),
            patch.object(config, "USE_DB", self.use_db),
            patch.object(config, "FRONTEND_ORIGINS", ["https://chaldak.vercel.app"]),
        ]
        for p in self.patches:
            p.start()
        app.dependency_overrides[get_user_id] = lambda: self.user
        self.client = TestClient(app)

    def tearDown(self):
        for p in self.patches:
            p.stop()
        app.dependency_overrides.clear()

    def test_공유_중인_공지_목록(self):
        res = self.client.get("/shares")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(
            res.json(),
            [
                {
                    "capture_id": "c1",
                    "title": "겨울 캠프 공지",
                    "url": "https://chaldak.vercel.app/s/tok1",
                    "shared_at": "2026-12-16T10:00:00+00:00",
                    "next_action": {
                        "id": "a1",
                        "title": "참가비 입금하기",
                        "datetime": "2099-12-12T14:59:00+00:00",
                        "all_day": True,
                    },
                    "actions": [{"action_id": "a1", "title": "참가비 입금하기", "done": 1, "capacity": 30}],
                }
            ],
        )
        self.assertEqual(self.db.asked_share_ids, [["s1"]])

    def test_공유한_게_없으면_빈_목록(self):
        self.user = "user-2"
        app.dependency_overrides[get_user_id] = lambda: "user-2"
        self.assertEqual(self.client.get("/shares").json(), [])

    def test_DB_오류는_500이고_내부_내용은_숨긴다(self):
        self.db.fail = True
        res = self.client.get("/shares")
        self.assertEqual(res.status_code, 500)
        self.assertNotIn("비밀 내용", res.text)


class NoDbTest(MySharesApiTest):
    use_db = False

    def test_공유_중인_공지_목록(self):
        self.assertEqual(self.client.get("/shares").status_code, 503)

    def test_공유한_게_없으면_빈_목록(self):
        pass

    def test_DB_오류는_500이고_내부_내용은_숨긴다(self):
        pass


if __name__ == "__main__":
    unittest.main()
