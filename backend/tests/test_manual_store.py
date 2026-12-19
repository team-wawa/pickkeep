"""저장 장소 조회·직접 저장 DB 함수(app/services/manual_store.py) 테스트.
Supabase에 실제로 요청하지 않고, 어떤 조건으로 물어보는지만 가짜 연결로 확인한다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.services import manual_store


class FakeTable:
    def __init__(self, name, log, fail_insert=False):
        self.name = name
        self.log = log
        self.fail_insert = fail_insert
        self.rows = []

    def __getattr__(self, op):
        def record(*args, **kwargs):
            if op == "insert" and self.fail_insert:
                raise RuntimeError("저장 실패")
            if op == "insert":
                self.rows = args[0] if isinstance(args[0], list) else [args[0]]
            self.log.append((self.name, op, *args))
            return self

        return record

    def execute(self):
        return SimpleNamespace(data=self.rows)


class ManualStoreTest(unittest.TestCase):
    def client(self, fail_actions=False):
        self.log = []
        tables = {
            "captures": FakeTable("captures", self.log),
            "actions": FakeTable("actions", self.log, fail_insert=fail_actions),
        }
        return SimpleNamespace(table=lambda name: tables[name])

    def test_저장_장소는_내_place_캡처만_최근_것부터(self):
        with patch.object(manual_store, "get_client", lambda: self.client()):
            manual_store.list_places("user-1")
        self.assertIn(("captures", "eq", "user_id", "user-1"), self.log)
        self.assertIn(("captures", "eq", "category", "place"), self.log)
        self.assertIn(("captures", "order", "created_at"), self.log)
        self.assertFalse(any(c[1:3] == ("eq", "area_tag") for c in self.log))

    def test_주소를_보려고_행동의_location도_가져온다(self):
        with patch.object(manual_store, "get_client", lambda: self.client()):
            manual_store.list_places("user-1")
        select = next(c[2] for c in self.log if c[1] == "select")
        self.assertIn("actions(action_type, location)", select)

    def test_원본과_행동을_같이_저장(self):
        capture = {"id": "c1", "title": "약속"}
        actions = [{"capture_id": "c1", "title": "저녁"}]
        with patch.object(manual_store, "get_client", lambda: self.client()):
            saved = manual_store.save_capture_with_actions(capture, actions)
        self.assertEqual(saved, actions)
        self.assertEqual([c[:2] for c in self.log], [("captures", "insert"), ("actions", "insert")])

    def test_행동이_없으면_원본만(self):
        with patch.object(manual_store, "get_client", lambda: self.client()):
            saved = manual_store.save_capture_with_actions({"id": "c1"}, [])
        self.assertEqual(saved, [])
        self.assertEqual([c[:2] for c in self.log], [("captures", "insert")])

    def test_행동_저장이_실패하면_원본을_지운다(self):
        with patch.object(manual_store, "get_client", lambda: self.client(fail_actions=True)):
            with self.assertRaises(RuntimeError):
                manual_store.save_capture_with_actions({"id": "c1"}, [{"title": "저녁"}])
        self.assertIn(("captures", "delete"), [c[:2] for c in self.log])
        self.assertIn(("captures", "eq", "id", "c1"), self.log)


if __name__ == "__main__":
    unittest.main()
