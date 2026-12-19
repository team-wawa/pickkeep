"""알림 문구와 발송(app/services/notifier.py) 테스트. 실제 푸시 서버·메일 서버에는 보내지 않는다.
backend 폴더에서: python -m unittest discover -s tests"""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pywebpush

from app import config
from app.services import notifier

ACTION = {
    "id": "a1",
    "capture_id": "c1",
    "action_type": "submission",
    "title": "MT 신청하기",
    "datetime": "2026-12-20T09:00:00+00:00",  # 한국 시간 18:00, 일요일
    "all_day": False,
    "lead_time_reason": "구글폼 작성에 시간이 걸릴 수 있어 하루 전 알림",
}
SUB = {"id": "s1", "endpoint": "https://push.example/abc", "keys": {"p256dh": "k", "auth": "a"}}


class MessageTest(unittest.TestCase):
    def test_날짜는_한국_시간과_요일(self):
        self.assertEqual(notifier.when_text(ACTION), "12월 20일(일) 18:00")

    def test_종일_일정은_시간_없이(self):
        self.assertEqual(notifier.when_text({**ACTION, "datetime": "2026-12-19T15:00:00Z", "all_day": True}), "12월 20일(일)")

    def test_날짜가_없으면_빈_문자열(self):
        self.assertEqual(notifier.when_text({**ACTION, "datetime": None}), "")

    def test_알림_내용(self):
        with patch.object(config, "FRONTEND_URL", "https://app.example"):
            msg = notifier.build_message(ACTION)
        self.assertEqual(msg["title"], "📝 MT 신청하기")
        self.assertEqual(msg["body"], "12월 20일(일) 18:00 · 구글폼 작성에 시간이 걸릴 수 있어 하루 전 알림")
        self.assertEqual(msg["url"], "https://app.example/captures/c1")
        self.assertEqual(msg["action_id"], "a1")

    def test_모르는_종류와_빈_이유(self):
        msg = notifier.build_message({**ACTION, "action_type": "other", "lead_time_reason": ""})
        self.assertTrue(msg["title"].startswith("🔔 "))
        self.assertEqual(msg["body"], "12월 20일(일) 18:00")


class SendPushTest(unittest.TestCase):
    def send(self, error=None):
        seen = {}

        def fake_webpush(**kwargs):
            seen.update(kwargs)
            if error:
                raise error

        with patch.object(pywebpush, "webpush", fake_webpush), patch.object(
            config, "VAPID_PRIVATE_KEY", "private"
        ), patch.object(config, "VAPID_SUBJECT", "mailto:team@example.com"):
            result = notifier.send_push(SUB, {"title": "제목", "body": "본문"})
        return result, seen

    def test_성공(self):
        result, seen = self.send()
        self.assertEqual(result, notifier.SENT)
        self.assertEqual(seen["subscription_info"], {"endpoint": SUB["endpoint"], "keys": SUB["keys"]})
        self.assertEqual(json.loads(seen["data"])["title"], "제목")
        self.assertEqual(seen["vapid_claims"], {"sub": "mailto:team@example.com"})

    def test_만료된_구독은_GONE(self):
        for status in (404, 410):
            with self.subTest(status=status):
                error = pywebpush.WebPushException("gone", response=SimpleNamespace(status_code=status))
                self.assertEqual(self.send(error)[0], notifier.GONE)

    def test_그_외_오류는_FAILED(self):
        error = pywebpush.WebPushException("server", response=SimpleNamespace(status_code=500))
        self.assertEqual(self.send(error)[0], notifier.FAILED)
        self.assertEqual(self.send(RuntimeError("network"))[0], notifier.FAILED)


class FakeSMTP:
    sent = []
    fail = False

    def __init__(self, host, port, timeout=None):
        self.host, self.port = host, port

    def starttls(self):
        pass

    def login(self, user, password):
        pass

    def send_message(self, mail):
        if FakeSMTP.fail:
            raise OSError("메일 서버 오류")
        FakeSMTP.sent.append(mail)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class SendEmailTest(unittest.TestCase):
    def setUp(self):
        FakeSMTP.sent = []
        FakeSMTP.fail = False

    def send(self):
        with patch.object(notifier.smtplib, "SMTP", FakeSMTP), patch.object(
            config, "SMTP_HOST", "smtp.example"
        ), patch.object(config, "SMTP_FROM", "noreply@example.com"):
            return notifier.send_email("me@example.com", {"title": "📝 MT 신청하기", "body": "본문", "url": "https://x/c1"})

    def test_성공(self):
        self.assertEqual(self.send(), notifier.SENT)
        mail = FakeSMTP.sent[0]
        self.assertEqual(mail["To"], "me@example.com")
        self.assertEqual(mail["Subject"], "📝 MT 신청하기")
        self.assertIn("https://x/c1", mail.get_content())

    def test_실패(self):
        FakeSMTP.fail = True
        self.assertEqual(self.send(), notifier.FAILED)


if __name__ == "__main__":
    unittest.main()
