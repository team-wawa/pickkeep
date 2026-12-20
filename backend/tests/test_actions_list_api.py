"""GET /actions 오류 응답 테스트 (#116).
DB 조회가 실패해도 에러 원문은 화면(detail)에 나가지 않아야 한다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import config
from app.auth import get_user_id
from app.main import app


class ActionsListErrorTest(unittest.TestCase):
    def setUp(self):
        self.patches = [
            patch.object(config, "USE_DB", True),
            patch(
                "app.routers.actions.list_actions_in_range",
                side_effect=RuntimeError("비밀 DB 주소 postgres://secret"),
            ),
        ]
        for p in self.patches:
            p.start()
        app.dependency_overrides[get_user_id] = lambda: "user-1"
        self.client = TestClient(app)

    def tearDown(self):
        for p in self.patches:
            p.stop()
        app.dependency_overrides.clear()

    def test_DB_오류는_500이고_원문은_숨김(self):
        res = self.client.get("/actions", params={"from": "2026-12-01", "to": "2026-12-31"})
        self.assertEqual(res.status_code, 500)
        detail = res.json()["detail"]
        self.assertEqual(detail, "일정을 불러오지 못했어요. 잠시 후 다시 시도해 주세요.")
        self.assertNotIn("비밀", detail)
        self.assertNotIn("postgres", detail)


class UndatedActionsApiTest(unittest.TestCase):
    """GET /actions/undated (홈 "날짜 없는 할 일")"""

    ROW = {
        "id": "a1",
        "capture_id": "c1",
        "user_id": "user-1",
        "action_type": "other",
        "title": "CU에서 바나나우유 교환하기",
        "datetime": None,
        "status": "todo",
        "evidence": "근거 문장",
        "captures": {"title": "CU 빙그레 바나나우유 교환권", "category": "gifticon"},
    }

    def setUp(self):
        self.use_db = patch.object(config, "USE_DB", True)
        self.use_db.start()
        app.dependency_overrides[get_user_id] = lambda: "user-1"
        self.client = TestClient(app)

    def tearDown(self):
        self.use_db.stop()
        app.dependency_overrides.clear()

    def test_목록_모양은_기간_조회와_같음(self):
        with patch("app.routers.actions.list_undated_actions", return_value=[self.ROW]) as query:
            res = self.client.get("/actions/undated")
        self.assertEqual(res.status_code, 200)
        query.assert_called_once_with("user-1")
        item = res.json()[0]
        self.assertEqual(item["title"], "CU에서 바나나우유 교환하기")
        self.assertIsNone(item["datetime"])
        self.assertEqual(item["captures"]["category"], "gifticon")
        self.assertNotIn("evidence", item)  # 상세 칸은 보내지 않음
        self.assertNotIn("user_id", item)

    def test_DB_설정이_없으면_빈_목록(self):
        with patch.object(config, "USE_DB", False):
            res = self.client.get("/actions/undated")
        self.assertEqual(res.json(), [])

    def test_DB_오류는_500이고_원문은_숨김(self):
        with patch(
            "app.routers.actions.list_undated_actions",
            side_effect=RuntimeError("비밀 DB 주소 postgres://secret"),
        ):
            res = self.client.get("/actions/undated")
        self.assertEqual(res.status_code, 500)
        self.assertNotIn("postgres", res.json()["detail"])


if __name__ == "__main__":
    unittest.main()
