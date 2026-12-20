"""행동 조회(db.list_actions_in_range)와 응답 모양(action_response) 테스트.
Supabase에 실제로 요청하지 않고, 어떤 조건으로 물어보는지만 가짜 연결로 확인한다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

from app.services import db
from app.services.action_response import ACTION_FIELDS, to_action_response

KST = timezone(timedelta(hours=9))


class FakeQuery:
    """Supabase 조회 흉내. 어떤 조건이 붙었는지 기록하고, 정해 둔 행을 돌려준다."""

    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def __getattr__(self, name):
        def record(*args, **kwargs):
            self.calls.append((name, *args, *kwargs.items()))
            return self

        return record

    def execute(self):
        return SimpleNamespace(data=self.rows)


class ListActionsInRangeTest(unittest.TestCase):
    def run_query(self, rows):
        query = FakeQuery(rows)
        client = SimpleNamespace(table=lambda name: (query.calls.append(("table", name)), query)[1])
        start = datetime(2026, 12, 7, tzinfo=KST)
        end = datetime(2026, 12, 14, tzinfo=KST)
        with patch.object(db, "get_client", lambda: client):
            result = db.list_actions_in_range("user-1", start, end)
        return result, query.calls

    def test_내_행동만_기간_안에서_날짜순으로_조회(self):
        _, calls = self.run_query([])
        self.assertIn(("table", "actions"), calls)
        self.assertIn(("eq", "user_id", "user-1"), calls)
        self.assertIn(("gte", "datetime", "2026-12-07T00:00:00+09:00"), calls)
        self.assertIn(("lt", "datetime", "2026-12-14T00:00:00+09:00"), calls)
        self.assertIn(("order", "datetime"), calls)

    def test_캡처_제목과_종류도_같이_가져옴(self):
        _, calls = self.run_query([])
        selects = [c[1] for c in calls if c[0] == "select"]
        self.assertTrue(any("captures(title, category)" in s for s in selects))

    def test_결과가_없으면_빈_목록(self):
        result, _ = self.run_query(None)
        self.assertEqual(result, [])


class ListUndatedActionsTest(unittest.TestCase):
    """홈 "날짜 없는 할 일" 조회 (db.list_undated_actions)"""

    def run_query(self, rows):
        query = FakeQuery(rows)
        client = SimpleNamespace(table=lambda name: (query.calls.append(("table", name)), query)[1])
        with patch.object(db, "get_client", lambda: client):
            result = db.list_undated_actions("user-1")
        return result, query.calls

    def test_내_행동중_날짜없고_안끝낸것만_최근순으로(self):
        _, calls = self.run_query([])
        self.assertIn(("table", "actions"), calls)
        self.assertIn(("eq", "user_id", "user-1"), calls)
        self.assertIn(("is_", "datetime", "null"), calls)
        self.assertIn(("eq", "status", "todo"), calls)
        self.assertIn(("order", "created_at", ("desc", True)), calls)

    def test_장소_가보기는_뺌(self):
        _, calls = self.run_query([])
        self.assertIn(("neq", "action_type", "visit"), calls)

    def test_캡처_제목과_종류도_같이_가져옴(self):
        _, calls = self.run_query([])
        selects = [c[1] for c in calls if c[0] == "select"]
        self.assertTrue(any("captures(title, category)" in s for s in selects))

    def test_결과가_없으면_빈_목록(self):
        result, _ = self.run_query(None)
        self.assertEqual(result, [])


class ActionResponseTest(unittest.TestCase):
    ROW = {
        "id": "a1",
        "capture_id": "c1",
        "user_id": "user-1",
        "action_type": "payment",
        "title": "참가비 입금하기",
        "datetime": "2026-12-12T23:59:00+09:00",
        "all_day": False,
        "location": None,
        "status": "todo",
        "notify_at": None,
        "lead_time_minutes": 1440,
        "confidence": "medium",
        "evidence": "참가비는 12/12까지",
        "quick_actions": [{"type": "copy", "label": "계좌번호 복사", "value": "000-00"}],
        "captures": {"title": "겨울 캠프 참가자 모집", "category": "notice"},
    }

    def test_목록에_필요한_칸만_보냄(self):
        item = to_action_response(self.ROW)
        self.assertEqual(set(item), set(ACTION_FIELDS) | {"captures"})
        self.assertNotIn("evidence", item)
        self.assertNotIn("user_id", item)

    def test_캡처_제목과_종류(self):
        self.assertEqual(
            to_action_response(self.ROW)["captures"],
            {"title": "겨울 캠프 참가자 모집", "category": "notice"},
        )

    def test_캡처가_없어도_빈_제목(self):
        row = {**self.ROW, "captures": None}
        self.assertEqual(to_action_response(row)["captures"], {"title": "", "category": None})

    def test_신뢰도_포함(self):
        self.assertEqual(to_action_response(self.ROW)["confidence"], "medium")


if __name__ == "__main__":
    unittest.main()
