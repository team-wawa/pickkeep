"""공유받은 사람 API 테스트 (app/routers/share_public.py): GET /share/{token}, POST /share/{token}/check.
로그인 없이 링크 토큰만으로 부른다. DB 함수(share_store)는 메모리 가짜로 바꾼다.
backend 폴더에서: python -m unittest discover -s tests"""

import copy
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.services import share_store

CAP = "11111111-1111-1111-1111-111111111111"
OTHER_CAP = "22222222-2222-2222-2222-222222222222"
PAY = "aaaaaaaa-0000-0000-0000-000000000001"
EVENT = "aaaaaaaa-0000-0000-0000-000000000002"
OTHER_ACTION = "aaaaaaaa-0000-0000-0000-000000000003"
ACCOUNT = {"type": "copy", "label": "계좌번호 복사", "value": "제주은행 000-00-000000 학생회"}


class FakeDB:
    def __init__(self):
        self.shares = {
            "tok": {"id": "s1", "capture_id": CAP, "token": "tok", "include_fields": {}, "expires_at": None},
            "old": {
                "id": "s2",
                "capture_id": CAP,
                "token": "old",
                "include_fields": {},
                "expires_at": "2026-01-01T00:00:00+00:00",
            },
        }
        self.captures = {
            CAP: {
                "title": "겨울 캠프 공지",
                "summary": "참가 신청과 입금 안내",
                "actions": [
                    {
                        "id": PAY,
                        "action_type": "payment",
                        "title": "참가비 입금하기",
                        "datetime": "2026-12-12T14:59:00+00:00",
                        "all_day": True,
                        "location": None,
                        "requirements": [],
                        "quick_actions": [ACCOUNT],
                        "capacity": 2,
                    },
                    {
                        "id": EVENT,
                        "action_type": "event",
                        "title": "캠프 출발",
                        "datetime": "2026-12-20T00:00:00+00:00",
                        "all_day": False,
                        "location": "정문 앞",
                        "requirements": [],
                        "quick_actions": [],
                        "capacity": None,
                    },
                ],
            }
        }
        self.action_capture = {PAY: CAP, EVENT: CAP, OTHER_ACTION: OTHER_CAP}
        # (share_id, action_id, nickname) → done. updated_at 순서 대신 넣은 순서를 쓴다
        self.checks = {("s1", PAY, "지민"): True}
        self.saved = []
        self.fail = False

    def _check(self):
        if self.fail:
            raise RuntimeError("DB 연결 실패: 비밀 내용")

    def get_share_by_token(self, token):
        self._check()
        return copy.deepcopy(self.shares.get(token))

    def get_shared_capture(self, cid):
        self._check()
        return copy.deepcopy(self.captures.get(cid))

    def get_action_in_capture(self, cid, aid):
        self._check()
        if self.action_capture.get(aid) != cid:
            return None
        capacity = next((a["capacity"] for a in self.captures[cid]["actions"] if a["id"] == aid), None)
        return {"id": aid, "capacity": capacity}

    def list_done_checks(self, sid):
        self._check()
        return [{"action_id": a, "nickname": n} for (s, a, n), done in self.checks.items() if s == sid and done]

    def save_check(self, sid, aid, nickname, done, now):
        self._check()
        self.saved.append((sid, aid, nickname, done))
        self.checks[(sid, aid, nickname)] = done


class PublicApiTestBase(unittest.TestCase):
    use_db = True

    def setUp(self):
        self.db = FakeDB()
        names = ["get_share_by_token", "get_shared_capture", "get_action_in_capture", "list_done_checks", "save_check"]
        self.patches = [patch.object(share_store, n, getattr(self.db, n)) for n in names]
        self.patches.append(patch.object(config, "USE_DB", self.use_db))
        for p in self.patches:
            p.start()
        self.client = TestClient(app)  # 로그인 토큰 없이 부른다

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def check(self, token="tok", **body):
        return self.client.post(f"/share/{token}/check", json=body)


class SharedPageTest(PublicApiTestBase):
    def test_로그인_없이_공유_페이지를_연다(self):
        res = self.client.get("/share/tok")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["title"], "겨울 캠프 공지")
        self.assertEqual([a["id"] for a in body["actions"]], [PAY, EVENT])
        self.assertEqual(body["actions"][0]["checked_by"], ["지민"])

    def test_계좌번호를_공유하지_않았으면_복사_버튼이_없다(self):
        body = self.client.get("/share/tok").json()
        self.assertEqual(body["actions"][0]["quick_actions"], [])
        self.assertNotIn("000-00-000000", self.client.get("/share/tok").text)

    def test_없는_링크는_404(self):
        self.assertEqual(self.client.get("/share/nope").status_code, 404)

    def test_너무_긴_토큰은_DB에_묻지_않고_404(self):
        self.db.fail = True
        self.assertEqual(self.client.get("/share/" + "x" * 100).status_code, 404)

    def test_만료된_링크는_410(self):
        res = self.client.get("/share/old")
        self.assertEqual(res.status_code, 410)
        self.assertEqual(res.json()["detail"], "공유 기간이 끝난 링크예요.")

    def test_DB_오류는_500이고_내부_내용은_숨긴다(self):
        self.db.fail = True
        res = self.client.get("/share/tok")
        self.assertEqual(res.status_code, 500)
        self.assertNotIn("비밀 내용", res.text)


class CheckTest(PublicApiTestBase):
    def test_완료_체크(self):
        res = self.check(action_id=EVENT, nickname="하늘", done=True)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"action_id": EVENT, "nickname": "하늘", "done": True, "checked_by": ["하늘"]})
        self.assertEqual(self.db.saved, [("s1", EVENT, "하늘", True)])

    def test_done을_안_보내면_완료로_본다(self):
        res = self.check(action_id=EVENT, nickname="하늘")
        self.assertTrue(res.json()["done"])

    def test_체크를_풀면_완료한_사람에서_빠진다(self):
        res = self.check(action_id=PAY, nickname="지민", done=False)
        self.assertEqual(res.json()["checked_by"], [])
        self.assertEqual(self.client.get("/share/tok").json()["actions"][0]["checked_by"], [])

    def test_닉네임_앞뒤_공백은_뺀다(self):
        res = self.check(action_id=EVENT, nickname="  하늘 ")
        self.assertEqual(res.json()["nickname"], "하늘")

    def test_같은_사람이_다시_눌러도_한_번만(self):
        res = self.check(action_id=PAY, nickname="지민", done=True)
        self.assertEqual(res.json()["checked_by"], ["지민"])

    def test_참여_인원이_다_차면_409(self):
        self.assertEqual(self.check(action_id=PAY, nickname="하늘").status_code, 200)
        res = self.check(action_id=PAY, nickname="바다")
        self.assertEqual(res.status_code, 409)
        self.assertNotIn(("s1", PAY, "바다", True), self.db.saved)

    def test_인원이_다_차도_이미_체크한_사람은_풀_수_있다(self):
        self.check(action_id=PAY, nickname="하늘")
        res = self.check(action_id=PAY, nickname="하늘", done=False)
        self.assertEqual(res.status_code, 200)

    def test_다른_공지의_행동은_404(self):
        res = self.check(action_id=OTHER_ACTION, nickname="하늘")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(self.db.saved, [])

    def test_만료된_링크로는_체크할_수_없다(self):
        self.assertEqual(self.check(token="old", action_id=PAY, nickname="하늘").status_code, 410)
        self.assertEqual(self.db.saved, [])

    def test_잘못된_요청은_422(self):
        cases = [
            {"action_id": PAY, "nickname": ""},
            {"action_id": PAY, "nickname": "   "},
            {"action_id": PAY, "nickname": "가" * 21},
            {"action_id": "abc", "nickname": "하늘"},
            {"nickname": "하늘"},
            {"action_id": PAY, "nickname": "하늘", "extra": 1},
        ]
        for body in cases:
            with self.subTest(body=body):
                self.assertEqual(self.client.post("/share/tok/check", json=body).status_code, 422)


class NoDbTest(PublicApiTestBase):
    use_db = False

    def test_DB_설정이_없으면_503(self):
        self.assertEqual(self.client.get("/share/tok").status_code, 503)
        self.assertEqual(self.check(action_id=PAY, nickname="하늘").status_code, 503)


if __name__ == "__main__":
    unittest.main()
