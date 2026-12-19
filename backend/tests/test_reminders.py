"""알림 발송 흐름(app/services/reminders.py) 테스트. DB·푸시·메일을 가짜로 바꿔서 누구에게 무엇으로 보내는지 본다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from unittest.mock import patch

from app import config
from app.services import notifier, push_store, reminders


def action(id_, user_id):
    return {"id": id_, "capture_id": "c1", "user_id": user_id, "action_type": "payment", "title": "입금하기",
            "datetime": "2026-12-20T09:00:00+00:00", "all_day": False, "lead_time_reason": ""}


def push_sub(id_, user_id, email=None):
    return {"id": id_, "user_id": user_id, "endpoint": f"https://push.example/{id_}", "keys": {}, "email": email}


def email_sub(id_, user_id, email):
    return {"id": id_, "user_id": user_id, "endpoint": None, "keys": None, "email": email}


class SendDueRemindersTest(unittest.TestCase):
    def run_send(self, actions, subs, push_results=None, use_push=True, use_email=True):
        push_results = push_results or {}
        log = {"push": [], "email": [], "deleted": [], "asked_users": None}

        def fake_subs(user_ids):
            log["asked_users"] = user_ids
            return [s for s in subs if s["user_id"] in user_ids]

        def fake_push(sub, message):
            log["push"].append((sub["id"], message["action_id"]))
            return push_results.get(sub["id"], notifier.SENT)

        def fake_email(to, message):
            log["email"].append((to, message["action_id"]))
            return notifier.SENT

        with patch.object(push_store, "claim_due_actions", lambda now: actions), patch.object(
            push_store, "subscriptions_for_users", fake_subs
        ), patch.object(push_store, "delete_subscription_by_id", lambda i: log["deleted"].append(i)), patch.object(
            notifier, "send_push", fake_push
        ), patch.object(notifier, "send_email", fake_email), patch.object(
            config, "USE_PUSH", use_push
        ), patch.object(config, "USE_EMAIL", use_email):
            summary = reminders.send_due_reminders()
        return summary, log

    def test_보낼_게_없으면_아무것도_안_함(self):
        summary, log = self.run_send([], [])
        self.assertEqual(summary["due"], 0)
        self.assertIsNone(log["asked_users"])

    def test_웹_푸시로_보냄(self):
        summary, log = self.run_send([action("a1", "u1")], [push_sub("s1", "u1", email="me@example.com")])
        self.assertEqual(log["push"], [("s1", "a1")])
        self.assertEqual(log["email"], [])  # 푸시가 됐으면 이메일은 안 보냄
        self.assertEqual(summary["pushed"], 1)

    def test_기기가_여러_개면_모두에게(self):
        _, log = self.run_send([action("a1", "u1")], [push_sub("s1", "u1"), push_sub("s2", "u1")])
        self.assertEqual(sorted(log["push"]), [("s1", "a1"), ("s2", "a1")])

    def test_다른_사람_구독으로는_안_보냄(self):
        _, log = self.run_send([action("a1", "u1")], [push_sub("s1", "u1"), push_sub("s9", "u2")])
        self.assertEqual(log["push"], [("s1", "a1")])
        self.assertEqual(log["asked_users"], ["u1"])

    def test_만료된_구독은_지우고_이메일로(self):
        summary, log = self.run_send(
            [action("a1", "u1"), action("a2", "u1")],
            [push_sub("s1", "u1"), email_sub("e1", "u1", "me@example.com")],
            push_results={"s1": notifier.GONE},
        )
        self.assertEqual(log["push"], [("s1", "a1")])  # 만료된 걸 안 뒤로는 다시 시도하지 않음
        self.assertEqual(log["email"], [("me@example.com", "a1"), ("me@example.com", "a2")])
        self.assertEqual(log["deleted"], ["s1"])
        self.assertEqual(summary["emailed"], 2)
        self.assertEqual(summary["expired_subscriptions"], 1)

    def test_같은_이메일은_한_번만(self):
        _, log = self.run_send(
            [action("a1", "u1")],
            [email_sub("e1", "u1", "me@example.com"), email_sub("e2", "u1", "me@example.com")],
        )
        self.assertEqual(log["email"], [("me@example.com", "a1")])

    def test_구독이_없으면_못_보냄(self):
        summary, log = self.run_send([action("a1", "u1")], [])
        self.assertEqual(summary["undelivered"], 1)
        self.assertEqual(log["push"] + log["email"], [])

    def test_웹_푸시_설정이_없으면_이메일만(self):
        summary, log = self.run_send(
            [action("a1", "u1")], [push_sub("s1", "u1", email="me@example.com")], use_push=False
        )
        self.assertEqual(log["push"], [])
        self.assertEqual(log["email"], [("me@example.com", "a1")])
        self.assertEqual(summary["emailed"], 1)


if __name__ == "__main__":
    unittest.main()
