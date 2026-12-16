"""알림 문구(app/services/notifier.py) 테스트.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from unittest.mock import patch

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


if __name__ == "__main__":
    unittest.main()
