"""기간 조회 날짜 범위(app/services/date_range.py) 테스트.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from datetime import datetime, timedelta

from app.services.date_range import KST, MAX_RANGE_DAYS, parse_datetime, parse_range


class ParseDatetimeTest(unittest.TestCase):
    def test_브라우저_Z_형식(self):
        # toISOString() 은 UTC. 2026-12-06T15:00Z = 한국 시간 12/7 0시
        dt = parse_datetime("2026-12-06T15:00:00.000Z", "from")
        self.assertEqual(dt.astimezone(KST), datetime(2026, 12, 7, 0, 0, tzinfo=KST))

    def test_한국_시간대_형식(self):
        dt = parse_datetime("2026-12-07T00:00:00+09:00", "from")
        self.assertEqual(dt, datetime(2026, 12, 7, tzinfo=KST))

    def test_시간대가_없으면_한국_시간(self):
        dt = parse_datetime("2026-12-07T00:00:00", "from")
        self.assertEqual(dt.tzinfo, KST)

    def test_빈_값은_오류(self):
        with self.assertRaises(ValueError):
            parse_datetime("", "from")

    def test_날짜가_아니면_오류(self):
        with self.assertRaises(ValueError):
            parse_datetime("다음 주", "from")


class ParseRangeTest(unittest.TestCase):
    def test_일주일은_통과(self):
        start, end = parse_range("2026-12-07T00:00:00+09:00", "2026-12-14T00:00:00+09:00")
        self.assertEqual(end - start, timedelta(days=7))

    def test_from이_to보다_늦으면_오류(self):
        with self.assertRaises(ValueError):
            parse_range("2026-12-14T00:00:00+09:00", "2026-12-07T00:00:00+09:00")

    def test_from과_to가_같으면_오류(self):
        with self.assertRaises(ValueError):
            parse_range("2026-12-07T00:00:00+09:00", "2026-12-07T00:00:00+09:00")

    def test_최대_기간은_통과(self):
        start = datetime(2026, 12, 1, tzinfo=KST)
        end = start + timedelta(days=MAX_RANGE_DAYS)
        parse_range(start.isoformat(), end.isoformat())

    def test_쿠폰_보관함_기간은_통과(self):
        # frontend/src/pages/CouponsPage.jsx: 지난 90일 ~ 앞으로 365일 (#110)
        today = datetime(2026, 12, 19, tzinfo=KST)
        start = today - timedelta(days=90)
        end = today + timedelta(days=365)
        parse_range(start.isoformat(), end.isoformat())

    def test_최대_기간을_넘으면_오류(self):
        start = datetime(2026, 12, 1, tzinfo=KST)
        end = start + timedelta(days=MAX_RANGE_DAYS, seconds=1)
        with self.assertRaises(ValueError):
            parse_range(start.isoformat(), end.isoformat())


if __name__ == "__main__":
    unittest.main()
