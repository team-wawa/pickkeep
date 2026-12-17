"""공유 링크 만들기·현황판 API 테스트 (app/routers/shares.py).
DB 함수(capture_store, share_store)를 메모리 가짜로 바꾸고, 실제 HTTP 요청처럼 TestClient 로 부른다.
backend 폴더에서: python -m unittest discover -s tests"""

import copy
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import config
from app.auth import get_user_id
from app.main import app
from app.routers import shares as shares_router
from app.services import capture_store, share_store

ME = "user-1"
OTHER = "user-2"
CAP = "11111111-1111-1111-1111-111111111111"
OTHER_CAP = "22222222-2222-2222-2222-222222222222"
NEW_CAP = "33333333-3333-3333-3333-333333333333"
MISSING = "99999999-9999-9999-9999-999999999999"
FRONT = "https://chaldak.vercel.app"


class FakeDB:
    """capture_store·share_store 흉내. user_id 가 다르면 없는 것처럼 다룬다."""

    def __init__(self):
        self.captures = {CAP: ME, OTHER_CAP: OTHER, NEW_CAP: ME}
        self.shares = {
            "s1": {"id": "s1", "capture_id": CAP, "user_id": ME, "token": "old-token", "include_fields": {}},
            "s2": {"id": "s2", "capture_id": OTHER_CAP, "user_id": OTHER, "token": "other", "include_fields": {}},
        }
        # list_done_checks 는 DB가 done=true 만 걸러 주므로, 여기에는 이미 걸러진 값만 둔다
        self.done_checks = {
            "s1": [
                {"action_id": "a1", "nickname": "지민"},
                {"action_id": "a2", "nickname": "지민"},
                {"action_id": "a1", "nickname": "하늘"},
            ]
        }
        self.inserted = []
        self.fail = False

    def _check(self):
        if self.fail:
            raise RuntimeError("DB 연결 실패: 비밀 내용")

    def capture_exists(self, uid, cid):
        self._check()
        return self.captures.get(cid) == uid

    def get_share_for_capture(self, uid, cid):
        self._check()
        for row in self.shares.values():
            if row["capture_id"] == cid and row["user_id"] == uid:
                return copy.deepcopy(row)
        return None

    def insert_share(self, row):
        self._check()
        saved = {"id": f"s{len(self.shares) + 1}", **row}
        self.shares[saved["id"]] = saved
        self.inserted.append(row)
        return copy.deepcopy(saved)

    def update_share_fields(self, uid, sid, fields):
        self._check()
        row = self.shares.get(sid)
        if not row or row["user_id"] != uid:
            return None
        row["include_fields"] = fields
        return copy.deepcopy(row)

    def list_done_checks(self, sid):
        self._check()
        return copy.deepcopy(self.done_checks.get(sid, []))


class ShareApiTestBase(unittest.TestCase):
    use_db = True

    def setUp(self):
        self.db = FakeDB()
        self.patches = [patch.object(capture_store, "capture_exists", self.db.capture_exists)]
        for name in ["get_share_for_capture", "insert_share", "update_share_fields", "list_done_checks"]:
            self.patches.append(patch.object(share_store, name, getattr(self.db, name)))
        self.patches += [
            patch.object(shares_router, "new_token", lambda: "new-token"),
            patch.object(config, "USE_DB", self.use_db),
            patch.object(config, "FRONTEND_ORIGINS", [FRONT]),
        ]
        for p in self.patches:
            p.start()
        app.dependency_overrides[get_user_id] = lambda: ME
        self.client = TestClient(app)

    def tearDown(self):
        for p in self.patches:
            p.stop()
        app.dependency_overrides.clear()


class CreateShareTest(ShareApiTestBase):
    def test_처음_공유하면_새_링크(self):
        res = self.client.post(f"/captures/{NEW_CAP}/share", json={"include_account": True})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"url": f"{FRONT}/s/new-token", "include_account": True})
        self.assertEqual(
            self.db.inserted,
            [{"capture_id": NEW_CAP, "user_id": ME, "token": "new-token", "include_fields": {"account": True}}],
        )

    def test_계좌번호는_기본으로_공유하지_않는다(self):
        res = self.client.post(f"/captures/{NEW_CAP}/share", json={})
        self.assertFalse(res.json()["include_account"])
        self.assertEqual(self.db.inserted[0]["include_fields"], {"account": False})

    def test_다시_공유하면_링크는_그대로_항목만_바꾼다(self):
        res = self.client.post(f"/captures/{CAP}/share", json={"include_account": True})
        self.assertEqual(res.json(), {"url": f"{FRONT}/s/old-token", "include_account": True})
        self.assertEqual(self.db.inserted, [])
        self.assertEqual(self.db.shares["s1"]["include_fields"], {"account": True})

    def test_남의_원본이나_없는_원본은_404(self):
        for cid in [OTHER_CAP, MISSING]:
            with self.subTest(cid=cid):
                res = self.client.post(f"/captures/{cid}/share", json={})
                self.assertEqual(res.status_code, 404)
        self.assertEqual(self.db.shares["s2"]["include_fields"], {})

    def test_모르는_칸은_422(self):
        res = self.client.post(f"/captures/{NEW_CAP}/share", json={"include_acount": True})
        self.assertEqual(res.status_code, 422)

    def test_원본_id가_uuid가_아니면_422(self):
        res = self.client.post("/captures/abc/share", json={})
        self.assertEqual(res.status_code, 422)

    def test_DB_오류는_500이고_내부_내용은_숨긴다(self):
        self.db.fail = True
        res = self.client.post(f"/captures/{NEW_CAP}/share", json={})
        self.assertEqual(res.status_code, 500)
        self.assertNotIn("비밀 내용", res.text)


class ShareStatusTest(ShareApiTestBase):
    def test_현황판은_링크와_완료_체크_목록(self):
        res = self.client.get(f"/captures/{CAP}/share")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(
            res.json(),
            {
                "url": f"{FRONT}/s/old-token",
                "include_account": False,
                "checks": [
                    {"action_id": "a1", "nickname": "지민"},
                    {"action_id": "a2", "nickname": "지민"},
                    {"action_id": "a1", "nickname": "하늘"},
                ],
            },
        )

    def test_아직_공유하지_않은_공지는_404(self):
        res = self.client.get(f"/captures/{NEW_CAP}/share")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json()["detail"], "아직 공유하지 않은 공지예요.")

    def test_남의_공지_현황판은_404(self):
        res = self.client.get(f"/captures/{OTHER_CAP}/share")
        self.assertEqual(res.status_code, 404)
        self.assertNotIn("other", res.text)


class NoDbTest(ShareApiTestBase):
    use_db = False

    def test_DB_설정이_없으면_503(self):
        self.assertEqual(self.client.post(f"/captures/{CAP}/share", json={}).status_code, 503)
        self.assertEqual(self.client.get(f"/captures/{CAP}/share").status_code, 503)


if __name__ == "__main__":
    unittest.main()
