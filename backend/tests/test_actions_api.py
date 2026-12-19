"""GET /actions (app/routers/actions.py) 테스트.
DB 조회 함수를 가짜로 바꿔서, API가 기간 검사·로그인 사용자 전달·응답 정리를 제대로 하는지 확인한다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi import HTTPException

from app.routers import actions

KST = timezone(timedelta(hours=9))
FROM = "2026-12-06T15:00:00.000Z"  # 브라우저 toISOString() 형식 = 한국 시간 12/7 0시
TO = "2026-12-13T15:00:00.000Z"

ROW = {
    "id": "a1",
    "capture_id": "c1",
    "user_id": "user-1",
    "action_type": "payment",
    "title": "참가비 입금하기",
    "datetime": "2026-12-12T23:59:00+09:00",
    "evidence": "참가비는 12/12까지",
    "captures": {"title": "겨울 캠프 참가자 모집", "category": "notice"},
}


class ListActionsApiTest(unittest.TestCase):
    def call(self, from_=FROM, to=TO, user_id="user-1", use_db=True, rows=None, error=None):
        seen = {}

        def fake_list(uid, start, end):
            seen.update(user_id=uid, start=start, end=end)
            if error:
                raise error
            return rows if rows is not None else [ROW]

        with patch.object(actions.config, "USE_DB", use_db), patch.object(
            actions, "list_actions_in_range", fake_list
        ):
            result = actions.list_actions(from_=from_, to=to, user_id=user_id)
        return result, seen

    def test_로그인_사용자와_기간으로_조회(self):
        _, seen = self.call()
        self.assertEqual(seen["user_id"], "user-1")
        self.assertEqual(seen["start"], datetime(2026, 12, 7, tzinfo=KST))
        self.assertEqual(seen["end"], datetime(2026, 12, 14, tzinfo=KST))

    def test_응답은_목록용_칸만(self):
        result, _ = self.call()
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "참가비 입금하기")
        self.assertEqual(result[0]["captures"], {"title": "겨울 캠프 참가자 모집", "category": "notice"})
        self.assertNotIn("evidence", result[0])

    def test_잘못된_기간은_400(self):
        with self.assertRaises(HTTPException) as ctx:
            self.call(from_=TO, to=FROM)
        self.assertEqual(ctx.exception.status_code, 400)

    def test_날짜_형식이_틀리면_400(self):
        with self.assertRaises(HTTPException) as ctx:
            self.call(from_="이번 주")
        self.assertEqual(ctx.exception.status_code, 400)

    def test_Supabase_설정이_없으면_빈_목록(self):
        result, seen = self.call(use_db=False, user_id=None)
        self.assertEqual(result, [])
        self.assertEqual(seen, {})  # DB 조회를 하지 않음

    def test_DB_오류는_500(self):
        with self.assertRaises(HTTPException) as ctx:
            self.call(error=RuntimeError("연결 실패"))
        self.assertEqual(ctx.exception.status_code, 500)


if __name__ == "__main__":
    unittest.main()
