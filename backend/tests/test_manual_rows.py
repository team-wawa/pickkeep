"""직접 등록 행 만들기(app/services/manual_rows.py) 테스트.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest

from app.services.ai import DEFAULT_LEAD_TIME
from app.services.manual_rows import appointment_rows, manual_capture_rows


class AppointmentRowsTest(unittest.TestCase):
    BODY = {
        "title": "지민이랑 저녁",
        "datetime": "2026-12-20T09:00:00Z",
        "all_day": False,
        "area_tag": "성수",
        "location": None,
    }

    def test_원본은_manual이고_동네를_저장(self):
        capture, _ = appointment_rows(self.BODY, "user-1")
        self.assertEqual(capture["input_type"], "manual")
        self.assertEqual((capture["user_id"], capture["title"], capture["area_tag"]), ("user-1", "지민이랑 저녁", "성수"))

    def test_약속_원본의_종류는_대화_약속(self):
        capture, _ = appointment_rows(self.BODY, "user-1")
        self.assertEqual(capture["category"], "chat")

    def test_행동은_appointment_1개이고_원본과_연결(self):
        capture, actions = appointment_rows(self.BODY, "user-1")
        self.assertEqual(len(actions), 1)
        action = actions[0]
        self.assertEqual(action["action_type"], "appointment")
        self.assertEqual((action["capture_id"], action["user_id"]), (capture["id"], "user-1"))
        self.assertEqual(action["datetime"], "2026-12-20T09:00:00Z")

    def test_직접_넣은_행동은_확인이_필요_없다(self):
        action = appointment_rows(self.BODY, "user-1")[1][0]
        self.assertEqual((action["confidence"], action["edited_by_user"]), ("high", True))

    def test_약속_알림은_기본_2시간_전(self):
        action = appointment_rows(self.BODY, "user-1")[1][0]
        self.assertEqual(action["lead_time_minutes"], DEFAULT_LEAD_TIME["appointment"])

    def test_원본_id는_매번_새로(self):
        self.assertNotEqual(appointment_rows(self.BODY, "u")[0]["id"], appointment_rows(self.BODY, "u")[0]["id"])


class ManualCaptureRowsTest(unittest.TestCase):
    BODY = {
        "image_path": "someone-else.png",
        "category": "notice",
        "title": "겨울 캠프 공지",
        "description": "참가 신청과 입금 안내",
        "actions": [
            {"title": "참가비 입금", "action_type": "payment", "datetime": "2026-12-12T14:59:00Z", "all_day": True},
            {"title": "준비물 챙기기", "action_type": "other", "datetime": None, "all_day": False},
        ],
    }

    def test_원본은_manual이고_설명은_summary로(self):
        capture, _ = manual_capture_rows(self.BODY, "user-1")
        self.assertEqual(capture["input_type"], "manual")
        self.assertEqual((capture["category"], capture["summary"]), ("notice", "참가 신청과 입금 안내"))

    def test_보낸_image_path는_저장하지_않는다(self):
        capture, _ = manual_capture_rows(self.BODY, "user-1")
        self.assertNotIn("image_path", capture)

    def test_할_일마다_행동_1줄(self):
        capture, actions = manual_capture_rows(self.BODY, "user-1")
        self.assertEqual([a["title"] for a in actions], ["참가비 입금", "준비물 챙기기"])
        self.assertTrue(all(a["capture_id"] == capture["id"] for a in actions))

    def test_날짜가_있으면_종류별_알림_기본값_없으면_알림_없음(self):
        _, actions = manual_capture_rows(self.BODY, "user-1")
        self.assertEqual(actions[0]["lead_time_minutes"], DEFAULT_LEAD_TIME["payment"])
        self.assertIsNone(actions[1]["lead_time_minutes"])

    def test_장소는_동네와_위치를_저장(self):
        body = {
            "category": "place",
            "title": "성수 소금빵집",
            "area_tag": "성수",
            "actions": [{"title": "성수 소금빵집 가보기", "action_type": "visit", "datetime": None, "location": "성수동 1가"}],
        }
        capture, actions = manual_capture_rows(body, "user-1")
        self.assertEqual(capture["area_tag"], "성수")
        self.assertEqual((actions[0]["location"], actions[0]["lead_time_minutes"]), ("성수동 1가", None))

    def test_기프티콘_쿠폰_번호는_실행_버튼으로(self):
        quick = [{"type": "copy", "label": "쿠폰 번호 복사", "value": "1234 5678"}]
        body = {
            "category": "gifticon",
            "title": "아메리카노",
            "actions": [{"title": "쿠폰 사용하기", "action_type": "expiry", "datetime": "2027-01-31T15:00:00Z", "all_day": True, "location": "스타벅스", "quick_actions": quick}],
        }
        _, actions = manual_capture_rows(body, "user-1")
        self.assertEqual((actions[0]["location"], actions[0]["quick_actions"]), ("스타벅스", quick))

    def test_공지는_보낸_곳을_저장(self):
        capture, _ = manual_capture_rows({**self.BODY, "organizer": "컴퓨터공학과 학생회"}, "user-1")
        self.assertEqual(capture["organizer"], "컴퓨터공학과 학생회")

    def test_동네·실행_버튼이_없으면_빈값(self):
        capture, actions = manual_capture_rows(self.BODY, "user-1")
        self.assertIsNone(capture["area_tag"])
        self.assertIsNone(capture["organizer"])
        self.assertEqual(actions[0]["quick_actions"], [])

    def test_할_일이_없어도_원본은_만든다(self):
        capture, actions = manual_capture_rows({"title": "메모", "actions": []}, "user-1")
        self.assertEqual((capture["category"], actions), ("other", []))


if __name__ == "__main__":
    unittest.main()
