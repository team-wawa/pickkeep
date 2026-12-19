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


if __name__ == "__main__":
    unittest.main()
