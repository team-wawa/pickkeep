"""공유 링크 DB 함수(app/services/share_store.py) 테스트.
Supabase에 실제로 요청하지 않고, 어떤 조건으로 물어보는지만 가짜 연결로 확인한다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.services import share_store


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def __getattr__(self, name):
        def record(*args, **kwargs):
            self.calls.append((name, *args))
            return self

        return record

    def execute(self):
        return SimpleNamespace(data=self.rows)


class ShareStoreTest(unittest.TestCase):
    def run_store(self, fn, *args, rows=None):
        query = FakeQuery(rows if rows is not None else [])
        tables = []
        client = SimpleNamespace(table=lambda name: (tables.append(name), query)[1])
        with patch.object(share_store, "get_client", lambda: client):
            result = fn(*args)
        return result, tables, query.calls

    def test_공유한_사람_쪽_요청에는_내_user_id_조건(self):
        cases = [
            (share_store.get_share_for_capture, ("user-1", "c1")),
            (share_store.update_share_fields, ("user-1", "s1", {"account": True})),
        ]
        for fn, args in cases:
            with self.subTest(fn=fn.__name__):
                _, tables, calls = self.run_store(fn, *args)
                self.assertEqual(tables, ["shares"])
                self.assertIn(("eq", "user_id", "user-1"), calls)

    def test_공지의_공유_링크는_capture_id로_찾는다(self):
        row = {"id": "s1", "capture_id": "c1", "token": "tok"}
        result, _, calls = self.run_store(share_store.get_share_for_capture, "user-1", "c1", rows=[row])
        self.assertEqual(result, row)
        self.assertIn(("eq", "capture_id", "c1"), calls)

    def test_공유_링크가_없으면_None(self):
        result, _, _ = self.run_store(share_store.get_share_for_capture, "user-1", "c1")
        self.assertIsNone(result)

    def test_공유_항목만_바꾸고_토큰은_건드리지_않는다(self):
        _, _, calls = self.run_store(share_store.update_share_fields, "user-1", "s1", {"account": False})
        self.assertIn(("update", {"include_fields": {"account": False}}), calls)
        self.assertIn(("eq", "id", "s1"), calls)

    def test_저장_응답이_비어도_보낸_값을_돌려준다(self):
        row = {"capture_id": "c1", "user_id": "user-1", "token": "tok", "include_fields": {}}
        result, tables, calls = self.run_store(share_store.insert_share, row)
        self.assertEqual(result, row)
        self.assertEqual(tables, ["shares"])
        self.assertIn(("insert", row), calls)

    def test_완료_체크는_done이_true인_것만(self):
        checks = [{"action_id": "a1", "nickname": "지민"}]
        result, tables, calls = self.run_store(share_store.list_done_checks, "s1", rows=checks)
        self.assertEqual(result, checks)
        self.assertEqual(tables, ["share_checks"])
        self.assertIn(("eq", "share_id", "s1"), calls)
        self.assertIn(("eq", "done", True), calls)


class SharedPageStoreTest(ShareStoreTest):
    """공유받은 사람 쪽 함수 (로그인 없이 링크 토큰으로)"""

    def test_링크_토큰으로_공유_링크를_찾는다(self):
        row = {"id": "s1", "token": "tok"}
        result, tables, calls = self.run_store(share_store.get_share_by_token, "tok", rows=[row])
        self.assertEqual(result, row)
        self.assertEqual(tables, ["shares"])
        self.assertIn(("eq", "token", "tok"), calls)

    def test_공유_페이지는_숨길_칸을_처음부터_가져오지_않는다(self):
        _, tables, calls = self.run_store(share_store.get_shared_capture, "c1")
        self.assertEqual(tables, ["captures"])
        select = next(c[1] for c in calls if c[0] == "select")
        for hidden in ["image_path", "organizer", "evidence", "ai_raw", "user_id", "*"]:
            with self.subTest(hidden=hidden):
                self.assertNotIn(hidden, select)
        self.assertIn(("eq", "id", "c1"), calls)

    def test_다른_공지의_행동은_못_찾는다(self):
        _, tables, calls = self.run_store(share_store.get_action_in_capture, "c1", "a1")
        self.assertEqual(tables, ["actions"])
        self.assertIn(("eq", "capture_id", "c1"), calls)
        self.assertIn(("eq", "id", "a1"), calls)

    def test_완료_체크는_같은_사람이면_같은_줄을_고친다(self):
        _, tables, calls = self.run_store(share_store.save_check, "s1", "a1", "지민", False, "2026-12-17T05:00:00+00:00")
        self.assertEqual(tables, ["share_checks"])
        self.assertIn(
            (
                "upsert",
                {
                    "share_id": "s1",
                    "action_id": "a1",
                    "nickname": "지민",
                    "done": False,
                    "updated_at": "2026-12-17T05:00:00+00:00",
                },
            ),
            calls,
        )


class MySharesStoreTest(ShareStoreTest):
    """내가 공유 중인 공지 목록 (홈)"""

    def test_내_공유_링크만_최근_것부터(self):
        _, tables, calls = self.run_store(share_store.list_my_shares, "user-1")
        self.assertEqual(tables, ["shares"])
        self.assertIn(("eq", "user_id", "user-1"), calls)
        self.assertIn(("order", "created_at"), calls)

    def test_완료_체크는_여러_링크를_한_번에_done만(self):
        _, tables, calls = self.run_store(share_store.list_done_checks_for_shares, ["s1", "s2"])
        self.assertEqual(tables, ["share_checks"])
        self.assertIn(("in_", "share_id", ["s1", "s2"]), calls)
        self.assertIn(("eq", "done", True), calls)

    def test_공유_링크가_없으면_DB에_묻지_않는다(self):
        result, tables, _ = self.run_store(share_store.list_done_checks_for_shares, [])
        self.assertEqual((result, tables), ([], []))


if __name__ == "__main__":
    unittest.main()
