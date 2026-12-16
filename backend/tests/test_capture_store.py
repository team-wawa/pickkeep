"""원본·행동 1건 조회·수정·삭제(app/services/capture_store.py) 테스트.
Supabase에 실제로 요청하지 않고, 어떤 조건으로 물어보는지만 가짜 연결로 확인한다.
특히 모든 요청에 user_id 조건이 붙는지 (남의 데이터를 건드리지 않는지) 본다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.services import capture_store


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def __getattr__(self, name):
        def record(*args):
            self.calls.append((name, *args))
            return self

        return record

    def execute(self):
        return SimpleNamespace(data=self.rows)


class StoreTest(unittest.TestCase):
    def run_store(self, fn, *args, rows=None, bucket=None):
        query = FakeQuery(rows if rows is not None else [])
        tables = []
        client = SimpleNamespace(
            table=lambda name: (tables.append(name), query)[1],
            storage=SimpleNamespace(from_=lambda name: bucket),
        )
        with patch.object(capture_store, "get_client", lambda: client):
            result = fn(*args)
        return result, tables, query.calls

    def test_모든_요청에_내_user_id_조건(self):
        cases = [
            (capture_store.get_action, ("user-1", "a1")),
            (capture_store.update_action, ("user-1", "a1", {"status": "done"})),
            (capture_store.delete_action, ("user-1", "a1")),
        ]
        for fn, args in cases:
            with self.subTest(fn=fn.__name__):
                _, _, calls = self.run_store(fn, *args)
                self.assertIn(("eq", "user_id", "user-1"), calls)
                self.assertIn(("eq", "id", args[1]), calls)

    def test_없으면_None_또는_False(self):
        self.assertIsNone(self.run_store(capture_store.get_action, "user-1", "a1", rows=[])[0])
        self.assertIsNone(self.run_store(capture_store.update_action, "user-1", "a1", {}, rows=[])[0])
        self.assertFalse(self.run_store(capture_store.delete_action, "user-1", "a1", rows=[])[0])

    def test_있으면_첫_줄(self):
        row = {"id": "a1"}
        self.assertEqual(self.run_store(capture_store.get_action, "user-1", "a1", rows=[row])[0], row)
        self.assertTrue(self.run_store(capture_store.delete_action, "user-1", "a1", rows=[row])[0])


if __name__ == "__main__":
    unittest.main()
