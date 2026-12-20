"""후처리(PRD 13.4) 확인용 테스트. backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from datetime import datetime

from app.services.ai import DEFAULT_LEAD_TIME, KST, _normalize, _parse_with_retry

NOW = datetime(2026, 12, 5, 15, 0, tzinfo=KST)


def run(action: dict) -> tuple[dict, list]:
    """행동 1개를 후처리에 넣고 (행동, warnings) 를 돌려준다."""
    base = {
        "action_type": "payment",
        "title": "참가비 입금하기",
        "datetime": "2026-12-10T23:59:00+09:00",
        "all_day": False,
        "confidence": "high",
        "lead_time_minutes": 1440,
        "quick_actions": [],
    }
    result = _normalize({"source": {}, "actions": [{**base, **action}], "warnings": []}, now=NOW)
    return result["actions"][0], result["warnings"]


class LeadTimeTest(unittest.TestCase):
    def test_정상_값은_그대로(self):
        action, _ = run({"lead_time_minutes": 60})
        self.assertEqual(action["lead_time_minutes"], 60)

    def test_음수는_기본값(self):
        action, _ = run({"lead_time_minutes": -5})
        self.assertEqual(action["lead_time_minutes"], DEFAULT_LEAD_TIME["payment"])

    def test_1년_초과는_기본값(self):
        action, _ = run({"lead_time_minutes": 365 * 24 * 60 + 1})
        self.assertEqual(action["lead_time_minutes"], DEFAULT_LEAD_TIME["payment"])


class ExpiryTest(unittest.TestCase):
    """유효기간이 날짜만 있는 쿠폰은 직접 등록과 같게: 종일 + 3일 전 (한밤중 알림 방지)"""

    def test_시각_없는_유효기간은_종일과_기본_알림_시점(self):
        action, _ = run(
            {
                "action_type": "expiry",
                "datetime": "2027-01-15T23:59:00+09:00",
                "lead_time_minutes": 1440,
                "lead_time_reason": "하루 전에 알림",
            }
        )
        self.assertTrue(action["all_day"])
        self.assertEqual(action["lead_time_minutes"], DEFAULT_LEAD_TIME["expiry"])
        self.assertEqual(action["lead_time_reason"], "기본 알림 시점")
        self.assertEqual(action["datetime"], "2027-01-15T23:59:00+09:00")  # 날짜는 그대로

    def test_UTC로_온_23시59분도_한국_시간으로_본다(self):
        action, _ = run({"action_type": "expiry", "datetime": "2027-01-15T14:59:00Z"})
        self.assertTrue(action["all_day"])
        self.assertEqual(action["lead_time_minutes"], DEFAULT_LEAD_TIME["expiry"])

    def test_AI가_종일로_준_유효기간도_기본_알림_시점(self):
        action, _ = run(
            {"action_type": "expiry", "datetime": "2027-01-15T00:00:00+09:00", "all_day": True, "lead_time_minutes": 60}
        )
        self.assertTrue(action["all_day"])
        self.assertEqual(action["lead_time_minutes"], DEFAULT_LEAD_TIME["expiry"])

    def test_시각이_적힌_유효기간은_그대로(self):
        action, _ = run({"action_type": "expiry", "datetime": "2026-12-10T18:00:00+09:00", "lead_time_minutes": 120})
        self.assertFalse(action["all_day"])
        self.assertEqual(action["lead_time_minutes"], 120)

    def test_다른_종류의_23시59분_마감은_그대로(self):
        action, _ = run({"lead_time_minutes": 1440})  # payment, 23:59
        self.assertFalse(action["all_day"])
        self.assertEqual(action["lead_time_minutes"], 1440)

    def test_날짜_없는_유효기간은_알림_없음(self):
        action, _ = run({"action_type": "expiry", "datetime": None, "lead_time_minutes": 1440})
        self.assertIsNone(action["lead_time_minutes"])


class DateTest(unittest.TestCase):
    def test_가까운_미래는_그대로(self):
        action, warnings = run({})
        self.assertEqual(action["confidence"], "high")
        self.assertEqual(warnings, [])

    def test_과거_날짜는_경고와_low(self):
        action, warnings = run({"datetime": "2026-12-04T23:59:00+09:00"})
        self.assertEqual(action["confidence"], "low")
        self.assertEqual(len(warnings), 1)

    def test_1년_넘게_남은_날짜는_경고와_low(self):
        action, warnings = run({"datetime": "2028-01-01T10:00:00+09:00"})
        self.assertEqual(action["confidence"], "low")
        self.assertEqual(len(warnings), 1)

    def test_오늘_종일_일정은_과거가_아님(self):
        action, warnings = run({"datetime": "2026-12-05T09:00:00+09:00", "all_day": True})
        self.assertEqual(action["confidence"], "high")
        self.assertEqual(warnings, [])

    def test_날짜가_없으면_검사하지_않음(self):
        action, warnings = run({"datetime": None})
        self.assertEqual(action["confidence"], "high")
        self.assertEqual(warnings, [])

    def test_시간대가_없으면_한국_시간을_붙여_저장(self):
        # AI가 +09:00 을 빼먹어도 DB에 UTC 로 들어가 9시간 밀리지 않게 (#136)
        action, warnings = run({"datetime": "2026-12-10T18:00:00"})
        self.assertEqual(action["datetime"], "2026-12-10T18:00:00+09:00")
        self.assertEqual(action["confidence"], "high")
        self.assertEqual(warnings, [])

    def test_날짜만_있으면_그날_0시_한국_시간(self):
        action, _ = run({"datetime": "2026-12-10", "all_day": True})
        self.assertEqual(action["datetime"], "2026-12-10T00:00:00+09:00")

    def test_시간대가_있으면_그대로(self):
        for value in ["2026-12-10T18:00:00+09:00", "2026-12-10T09:00:00Z"]:
            with self.subTest(value=value):
                action, _ = run({"datetime": value})
                self.assertEqual(action["datetime"], value)

    def test_읽을_수_없는_날짜는_비움(self):
        action, warnings = run({"datetime": "다음 주 금요일"})
        self.assertIsNone(action["datetime"])
        self.assertEqual(action["confidence"], "low")


class AccountTest(unittest.TestCase):
    def copy(self, value: str, label: str = "계좌번호 복사") -> dict:
        return {"quick_actions": [{"type": "copy", "label": label, "value": value}]}

    def test_은행과_예금주가_붙어도_정상(self):
        action, warnings = run(self.copy("제주은행 000-00-000000 학생회"))
        self.assertEqual(action["confidence"], "high")
        self.assertEqual(warnings, [])

    def test_글자가_섞인_계좌번호는_low(self):
        action, warnings = run(self.copy("제주은행 0O0-0B-00 학생회"))
        self.assertEqual(action["confidence"], "low")
        self.assertEqual(len(warnings), 1)

    def test_계좌가_아닌_복사_값은_검사하지_않음(self):
        action, warnings = run(self.copy("30,000원", label="금액 복사"))
        self.assertEqual(action["confidence"], "high")


class RetryTest(unittest.TestCase):
    def test_두_번째에_성공하면_결과를_돌려줌(self):
        answers = iter(["JSON 아님", '{"actions": []}'])
        self.assertEqual(_parse_with_retry(lambda: next(answers)), {"actions": []})

    def test_두_번_다_실패하면_실패_안내(self):
        calls = []

        def ask():
            calls.append(1)
            return None

        with self.assertRaises(ValueError) as ctx:
            _parse_with_retry(ask)
        self.assertEqual(len(calls), 2)
        self.assertIn("분석에 실패했어요", str(ctx.exception))


class NoDateTest(unittest.TestCase):
    def test_visit은_알림_없음(self):
        action, _ = run({"action_type": "visit", "datetime": None, "lead_time_minutes": 1440})
        self.assertIsNone(action["lead_time_minutes"])

    def test_날짜가_없으면_알림_없음(self):
        action, _ = run({"datetime": None})
        self.assertIsNone(action["lead_time_minutes"])

    def test_읽을_수_없는_날짜는_알림도_없음(self):
        action, _ = run({"datetime": "다음 주 금요일"})
        self.assertIsNone(action["datetime"])
        self.assertIsNone(action["lead_time_minutes"])


def run_with_warning(datetimes: list, warnings: list) -> list:
    """날짜 목록으로 행동을 만들고 AI 경고를 넣어 후처리한 뒤 warnings 를 돌려준다."""
    actions = [
        {"action_type": "event", "title": f"행사 {i}", "datetime": d, "confidence": "high"}
        for i, d in enumerate(datetimes)
    ]
    result = _normalize({"source": {}, "actions": actions, "warnings": list(warnings)}, now=NOW)
    return result["warnings"]


class YearGuessWarningTest(unittest.TestCase):
    def test_날짜가_모두_올해면_연도_추정_경고를_뺌(self):
        warnings = run_with_warning(
            ["2026-12-20T14:00:00+09:00"], ["연도가 없어 2026년으로 추정했어요"]
        )
        self.assertEqual(warnings, [])

    def test_년도라고_써도_뺌(self):
        warnings = run_with_warning(["2026-12-20T14:00:00+09:00"], ["년도 정보가 없어요"])
        self.assertEqual(warnings, [])

    def test_내년으로_넘어간_날짜가_있으면_남김(self):
        warnings = run_with_warning(
            ["2026-12-20T14:00:00+09:00", "2027-01-05T14:00:00+09:00"],
            ["연도가 없어 2027년으로 추정했어요"],
        )
        self.assertEqual(warnings, ["연도가 없어 2027년으로 추정했어요"])

    def test_연도와_상관없는_경고는_남김(self):
        warnings = run_with_warning(["2026-12-20T14:00:00+09:00"], ["글씨가 잘려 읽기 어려워요"])
        self.assertEqual(warnings, ["글씨가 잘려 읽기 어려워요"])

    def test_지난_날짜_경고는_그대로(self):
        warnings = run_with_warning(
            ["2026-12-01T14:00:00+09:00"], ["연도가 없어 2026년으로 추정했어요"]
        )
        self.assertEqual(len(warnings), 1)
        self.assertIn("이미 지났어요", warnings[0])


if __name__ == "__main__":
    unittest.main()
