"""내가 공유 중인 공지 목록 응답 모양(app/services/my_shares_response.py) 테스트.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from app import config
from app.services.my_shares_response import next_action, to_my_shares

NOW = datetime(2026, 12, 17, 5, 0, tzinfo=timezone.utc)


def action(id_, datetime_=None, status="todo", **extra):
    return {"id": id_, "title": f"할 일 {id_}", "datetime": datetime_, "all_day": False, "status": status, "capacity": None, **extra}


class NextActionTest(unittest.TestCase):
    def test_안_지난_것_중_가장_빠른_것(self):
        actions = [
            action("late", "2026-12-25T00:00:00+00:00"),
            action("soon", "2026-12-18T00:00:00+00:00"),
            action("past", "2026-12-10T00:00:00+00:00"),
        ]
        self.assertEqual(next_action(actions, NOW)["id"], "soon")

    def test_완료한_행동과_날짜_없는_행동은_빼고(self):
        actions = [
            action("done", "2026-12-18T00:00:00+00:00", status="done"),
            action("undated"),
            action("next", "2026-12-19T00:00:00+00:00"),
        ]
        self.assertEqual(next_action(actions, NOW)["id"], "next")

    def test_시간대가_달라도_실제_시각으로_비교(self):
        actions = [
            action("kst", "2026-12-17T15:00:00+09:00"),  # = 06:00Z
            action("utc", "2026-12-17T07:00:00Z"),
        ]
        self.assertEqual(next_action(actions, NOW)["id"], "kst")

    def test_오늘이_기한인_종일_일정은_아직_안_지났다(self):
        # NOW = 12/17 14:00 (한국 시간). 종일 일정은 그날 0시(한국 시간)로 저장된다
        today = action("today", "2026-12-16T15:00:00+00:00", all_day=True)  # = 12/17 00:00 KST
        self.assertEqual(next_action([today], NOW)["id"], "today")

    def test_어제가_기한인_종일_일정은_지났다(self):
        yesterday = action("yesterday", "2026-12-15T15:00:00+00:00", all_day=True)  # = 12/16 00:00 KST
        self.assertIsNone(next_action([yesterday], NOW))

    def test_종일이_아니면_시각으로_비교(self):
        # 오늘 13:00(한국 시간)은 이미 지남
        past = action("past-today", "2026-12-17T04:00:00+00:00")
        self.assertIsNone(next_action([past], NOW))

    def test_오늘_종일_일정이_내일_일정보다_먼저(self):
        actions = [
            action("tomorrow", "2026-12-18T01:00:00+00:00"),
            action("today", "2026-12-16T15:00:00+00:00", all_day=True),
        ]
        self.assertEqual(next_action(actions, NOW)["id"], "today")

    def test_남은_게_없으면_None(self):
        self.assertIsNone(next_action([action("past", "2026-12-01T00:00:00+00:00")], NOW))
        self.assertIsNone(next_action([], NOW))


class MySharesTest(unittest.TestCase):
    SHARES = [
        {
            "id": "s1",
            "capture_id": "c1",
            "token": "tok1",
            "created_at": "2026-12-16T10:00:00+00:00",
            "captures": {
                "title": "겨울 캠프 공지",
                "actions": [
                    action("a-event", "2026-12-20T00:00:00+00:00"),
                    action("a-pay", "2026-12-18T00:00:00+00:00", capacity=30),
                    action("a-undated"),
                ],
            },
        },
        {"id": "s2", "capture_id": "c2", "token": "tok2", "created_at": "2026-12-15T10:00:00+00:00", "captures": None},
    ]
    CHECKS = [
        {"share_id": "s1", "action_id": "a-pay"},
        {"share_id": "s1", "action_id": "a-pay"},
        {"share_id": "s1", "action_id": "a-event"},
        {"share_id": "s2", "action_id": "a-pay"},  # 다른 공유 링크의 체크는 세지 않는다
    ]

    def result(self):
        with patch.object(config, "FRONTEND_ORIGINS", ["https://chaldak.vercel.app"]):
            return to_my_shares(self.SHARES, self.CHECKS, NOW)

    def test_공지마다_제목_링크_다음_기한(self):
        first = self.result()[0]
        self.assertEqual(first["capture_id"], "c1")
        self.assertEqual(first["title"], "겨울 캠프 공지")
        self.assertEqual(first["url"], "https://chaldak.vercel.app/s/tok1")
        self.assertEqual(first["next_action"]["id"], "a-pay")

    def test_행동별_완료_인원과_참여_가능_인원(self):
        counts = {a["action_id"]: (a["done"], a["capacity"]) for a in self.result()[0]["actions"]}
        self.assertEqual(counts, {"a-pay": (2, 30), "a-event": (1, None), "a-undated": (0, None)})

    def test_행동은_날짜순_날짜_없는_건_뒤로(self):
        self.assertEqual([a["action_id"] for a in self.result()[0]["actions"]], ["a-pay", "a-event", "a-undated"])

    def test_순서는_DB가_준_최근_공유_순서_그대로(self):
        self.assertEqual([s["capture_id"] for s in self.result()], ["c1", "c2"])

    def test_공지_내용이_없어도_빈_값으로(self):
        second = self.result()[1]
        self.assertEqual((second["title"], second["next_action"], second["actions"]), ("", None, []))


if __name__ == "__main__":
    unittest.main()
