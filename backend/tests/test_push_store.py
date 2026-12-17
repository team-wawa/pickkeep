"""웹 푸시 구독·알림 대상 조회(app/services/push_store.py) 테스트.
Supabase에 실제로 요청하지 않고, 어떤 조건으로 물어보는지만 가짜 연결로 확인한다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

from app.services import push_store

KST = timezone(timedelta(hours=9))


class FakeQuery:
    def __init__(self, results):
        self.results = list(results)  # execute() 마다 하나씩 돌려줌
        self.calls = []

    def __getattr__(self, name):
        def record(*args, **kwargs):
            self.calls.append((name, *args, *sorted(kwargs.items())))
            return self

        return record

    def execute(self):
        self.calls.append(("execute",))
        return SimpleNamespace(data=self.results.pop(0) if self.results else [])


class PushStoreTest(unittest.TestCase):
    def run_store(self, fn, *args, results=()):
        query = FakeQuery(results)
        tables = []
        client = SimpleNamespace(table=lambda name: (tables.append(name), query)[1])
        with patch.object(push_store, "get_client", lambda: client):
            result = fn(*args)
        return result, tables, query.calls

    def test_보낼_행동은_표시하면서_가져옴(self):
        now = datetime(2026, 12, 18, 9, 0, tzinfo=KST)
        rows = [{"id": "a1"}]
        result, tables, calls = self.run_store(push_store.claim_due_actions, now, results=[rows])
        self.assertEqual(result, rows)
        self.assertEqual(tables, ["actions"])
        stamp = now.isoformat()
        self.assertIn(("update", {"notified_at": stamp}), calls)
        self.assertIn(("lte", "notify_at", stamp), calls)
        self.assertIn(("is_", "notified_at", "null"), calls)
        self.assertIn(("eq", "status", "todo"), calls)

    def test_하루보다_오래_지난_알림은_안_가져옴(self):
        # #76 마이그레이션이 예전 행동에도 notify_at 을 채워서, 지난 일정 알림이 한꺼번에 나가지 않게
        now = datetime(2026, 12, 18, 9, 0, tzinfo=KST)
        _, _, calls = self.run_store(push_store.claim_due_actions, now, results=[[]])
        a_day_ago = datetime(2026, 12, 17, 9, 0, tzinfo=KST).isoformat()
        self.assertIn(("gte", "notify_at", a_day_ago), calls)

    def test_구독은_endpoint_기준으로_덮어씀(self):
        keys = {"p256dh": "k", "auth": "a"}
        _, tables, calls = self.run_store(
            push_store.save_push_subscription, "u1", "https://push/abc", keys, None, results=[[{"id": "s1"}]]
        )
        self.assertEqual(tables, ["push_subscriptions"])
        upsert = [c for c in calls if c[0] == "upsert"][0]
        self.assertEqual(upsert[1], {"user_id": "u1", "endpoint": "https://push/abc", "keys": keys})
        self.assertIn(("on_conflict", "endpoint"), upsert)

    def test_이메일만_있는_줄이_있으면_고침(self):
        _, _, calls = self.run_store(
            push_store.save_email_only, "u1", "me@example.com", results=[[{"id": "e1"}], [{"id": "e1"}]]
        )
        self.assertIn(("is_", "endpoint", "null"), calls)
        self.assertIn(("update", {"email": "me@example.com"}), calls)
        self.assertNotIn("insert", [c[0] for c in calls])

    def test_이메일만_있는_줄이_없으면_새로(self):
        _, _, calls = self.run_store(push_store.save_email_only, "u1", "me@example.com", results=[[], [{"id": "e1"}]])
        self.assertIn(("insert", {"user_id": "u1", "email": "me@example.com"}), calls)

    def test_알림_끄기는_내_구독만(self):
        _, _, calls = self.run_store(push_store.delete_push_subscription, "u1", "https://push/abc")
        self.assertIn(("eq", "user_id", "u1"), calls)
        self.assertIn(("eq", "endpoint", "https://push/abc"), calls)

    def test_사용자_목록이_비면_조회_안_함(self):
        result, tables, _ = self.run_store(push_store.subscriptions_for_users, [])
        self.assertEqual((result, tables), ([], []))

    def test_사용자들의_구독_조회(self):
        _, _, calls = self.run_store(push_store.subscriptions_for_users, ["u1", "u2"])
        self.assertIn(("in_", "user_id", ["u1", "u2"]), calls)


if __name__ == "__main__":
    unittest.main()
