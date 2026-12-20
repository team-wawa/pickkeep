"""공유 페이지 응답 모양(app/services/share_response.py) 테스트.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from datetime import datetime, timedelta, timezone

from app.services.share_response import is_expired, public_quick_actions, to_shared_page

ACCOUNT = {"type": "copy", "label": "계좌번호 복사", "value": "제주은행 000-00-000000 학생회"}
FORM = {"type": "link", "label": "신청서 열기", "value": "https://forms.gle/abc"}
CALL = {"type": "call", "label": "전화하기", "value": "010-0000-0000"}
CODE = {"type": "copy", "label": "쿠폰 코드 복사", "value": "ABCD-1234"}


def capture(actions):
    return {"title": "겨울 캠프 공지", "summary": "참가 신청과 입금 안내", "actions": actions}


class ExpiredTest(unittest.TestCase):
    NOW = datetime(2026, 12, 17, 5, 0, tzinfo=timezone.utc)

    def test_만료_시각이_없으면_만료되지_않는다(self):
        self.assertFalse(is_expired({"expires_at": None}, self.NOW))
        self.assertFalse(is_expired({}, self.NOW))

    def test_만료_시각이_지나면_만료(self):
        self.assertTrue(is_expired({"expires_at": "2026-12-17T04:59:00+00:00"}, self.NOW))
        self.assertTrue(is_expired({"expires_at": "2026-12-17T05:00:00Z"}, self.NOW))

    def test_만료_시각_전이면_열린다(self):
        later = (self.NOW + timedelta(days=1)).isoformat()
        self.assertFalse(is_expired({"expires_at": later}, self.NOW))


class QuickActionsTest(unittest.TestCase):
    def test_계좌번호는_공유를_고른_경우에만(self):
        self.assertEqual(public_quick_actions([ACCOUNT, FORM], include_account=False), [FORM])
        self.assertEqual(public_quick_actions([ACCOUNT, FORM], include_account=True), [ACCOUNT, FORM])

    def test_이름에_계좌가_없어도_값이_계좌번호면_뺀다(self):
        # 예) AI가 "입금처 복사"처럼 이름을 다르게 붙인 경우 (#143 리뷰)
        deposit = {"type": "copy", "label": "입금처 복사", "value": "농협 352-1234-5678-91 학생회"}
        self.assertEqual(public_quick_actions([deposit, FORM], include_account=False), [FORM])
        self.assertEqual(public_quick_actions([deposit], include_account=True), [deposit])

    def test_전화번호_복사는_그대로(self):
        phone = {"type": "copy", "label": "연락처 복사", "value": "010-1234-5678"}
        self.assertEqual(public_quick_actions([phone], include_account=False), [phone])

    def test_계좌가_아닌_복사_버튼은_그대로(self):
        self.assertEqual(public_quick_actions([CODE, CALL], include_account=False), [CODE, CALL])

    def test_http가_아닌_링크는_뺀다(self):
        bad = [
            {"type": "link", "label": "열기", "value": "javascript:alert(1)"},
            {"type": "link", "label": "열기", "value": "  JavaScript:alert(1)"},
            {"type": "link", "label": "열기", "value": "data:text/html,hi"},
        ]
        self.assertEqual(public_quick_actions(bad + [FORM], include_account=True), [FORM])

    def test_없거나_이상한_값은_빈_목록(self):
        self.assertEqual(public_quick_actions(None, include_account=True), [])
        self.assertEqual(public_quick_actions(["문자열"], include_account=True), [])


class SharedPageTest(unittest.TestCase):
    ACTIONS = [
        {
            "id": "a-undated",
            "action_type": "other",
            "title": "준비물 챙기기",
            "datetime": None,
            "all_day": False,
            "location": None,
            "requirements": ["신분증", "", "학생증"],
            "quick_actions": [],
            "capacity": None,
        },
        {
            "id": "a-pay",
            "action_type": "payment",
            "title": "참가비 입금하기",
            "datetime": "2026-12-12T14:59:00+00:00",
            "all_day": True,
            "location": None,
            "requirements": [],
            "quick_actions": [ACCOUNT],
            "capacity": 30,
        },
        {
            "id": "a-event",
            "action_type": "event",
            "title": "캠프 출발",
            "datetime": "2026-12-20T00:00:00+00:00",
            "all_day": False,
            "location": "정문 앞",
            "requirements": ["침낭"],
            "quick_actions": [FORM],
            "capacity": None,
        },
    ]
    CHECKS = [
        {"action_id": "a-pay", "nickname": "지민"},
        {"action_id": "a-pay", "nickname": "하늘"},
        {"action_id": "a-event", "nickname": "지민"},
    ]

    def page(self, include_account=False):
        share = {"include_fields": {"account": include_account}}
        return to_shared_page(capture(self.ACTIONS), share, self.CHECKS)

    def test_제목과_요약(self):
        page = self.page()
        self.assertEqual((page["title"], page["summary"]), ("겨울 캠프 공지", "참가 신청과 입금 안내"))

    def test_날짜순이고_날짜_없는_행동은_뒤로(self):
        self.assertEqual([a["id"] for a in self.page()["actions"]], ["a-pay", "a-event", "a-undated"])

    def test_행동마다_완료한_사람(self):
        checked = {a["id"]: a["checked_by"] for a in self.page()["actions"]}
        self.assertEqual(checked, {"a-pay": ["지민", "하늘"], "a-event": ["지민"], "a-undated": []})

    def test_메모는_장소와_준비물(self):
        notes = {a["id"]: a["note"] for a in self.page()["actions"]}
        self.assertEqual(notes["a-event"], "정문 앞 · 준비물: 침낭")
        self.assertEqual(notes["a-undated"], "준비물: 신분증, 학생증")
        self.assertEqual(notes["a-pay"], "")

    def test_계좌번호는_공유_설정을_따른다(self):
        pay = lambda page: next(a for a in page["actions"] if a["id"] == "a-pay")
        self.assertEqual(pay(self.page(include_account=False))["quick_actions"], [])
        self.assertEqual(pay(self.page(include_account=True))["quick_actions"], [ACCOUNT])

    def test_보내는_칸은_정해진_것만(self):
        action = self.page()["actions"][0]
        self.assertEqual(
            set(action),
            {"id", "action_type", "title", "datetime", "all_day", "note", "quick_actions", "capacity", "checked_by"},
        )
        self.assertEqual(set(self.page()), {"title", "summary", "actions"})

    def test_공유_항목_설정이_없으면_계좌번호는_숨긴다(self):
        page = to_shared_page(capture(self.ACTIONS), {}, [])
        self.assertTrue(all(not a["quick_actions"] or a["id"] == "a-event" for a in page["actions"]))


class SharedPageMaskTest(unittest.TestCase):
    """계좌번호를 공유하지 않으면 글 속 계좌번호도 가린다 (#138)"""

    CAPTURE = {
        "title": "MT 참가비 안내 (농협 352-1234-5678-91)",
        "summary": "참가비 2만원은 농협 352-1234-5678-91 학생회로. 문의 010-1234-5678",
        "actions": [
            {
                "id": "a1",
                "action_type": "payment",
                "title": "352-1234-5678-91로 입금하기",
                "datetime": "2026-12-12T14:59:00+00:00",
                "all_day": True,
                "location": None,
                "requirements": ["입금자명: 학번+이름"],
                "quick_actions": [],
                "capacity": None,
            }
        ],
    }

    def page(self, include_account):
        return to_shared_page(self.CAPTURE, {"include_fields": {"account": include_account}}, [])

    def test_공유하지_않으면_제목·요약·행동_제목의_계좌번호를_가린다(self):
        page = self.page(False)
        self.assertNotIn("352-1234-5678-91", str(page))
        self.assertEqual(page["title"], "MT 참가비 안내 (농협 ***)")
        self.assertEqual(page["actions"][0]["title"], "***로 입금하기")

    def test_전화번호는_가리지_않는다(self):
        self.assertIn("010-1234-5678", self.page(False)["summary"])

    def test_공유하기로_했으면_그대로(self):
        page = self.page(True)
        self.assertIn("352-1234-5678-91", page["summary"])
        self.assertEqual(page["actions"][0]["title"], "352-1234-5678-91로 입금하기")


if __name__ == "__main__":
    unittest.main()
