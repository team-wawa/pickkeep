"""글 속 계좌번호 가리기(app/services/account_mask.py) 테스트.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest

from app.services.account_mask import MASK, has_account_number, mask_account_numbers


class AccountMaskTest(unittest.TestCase):
    def test_계좌번호는_가린다(self):
        cases = {
            "농협 352-1234-5678-91 학생회로 입금": f"농협 {MASK} 학생회로 입금",
            "제주은행 000-00-000000 으로": f"제주은행 {MASK} 으로",
            "계좌 3021234567890 (국민)": f"계좌 {MASK} (국민)",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(mask_account_numbers(text), expected)

    def test_전화번호는_그대로(self):
        for text in ["문의 010-1234-5678", "학과 사무실 02-123-4567", "064-754-1234", "01012345678로 연락"]:
            with self.subTest(text=text):
                self.assertEqual(mask_account_numbers(text), text)

    def test_날짜와_짧은_숫자는_그대로(self):
        for text in ["12/24까지 2026-12-24 마감", "참가비 20000원", "1234 5678 9012 쿠폰"]:
            with self.subTest(text=text):
                self.assertEqual(mask_account_numbers(text), text)

    def test_한_글에_여러_개면_다_가린다(self):
        text = "1차 352-1234-5678-91, 2차 110-123-456789"
        self.assertEqual(mask_account_numbers(text), f"1차 {MASK}, 2차 {MASK}")

    def test_앞뒤에_하이픈이_붙어도_가린다(self):
        cases = {
            "352-1234-5678-91-학생회": f"{MASK}-학생회",
            "입금-352-1234-5678-91": f"입금-{MASK}",
            "(입금-352-1234-5678-91-학생회)": f"(입금-{MASK}-학생회)",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(mask_account_numbers(text), expected)

    def test_하이픈이_붙은_전화번호와_날짜는_그대로(self):
        for text in ["문의-010-1234-5678", "마감-2026-12-24-까지"]:
            with self.subTest(text=text):
                self.assertEqual(mask_account_numbers(text), text)

    def test_계좌번호가_들어_있는지(self):
        self.assertTrue(has_account_number("농협 352-1234-5678-91 학생회"))
        self.assertTrue(has_account_number("3021234567890"))
        for text in ["010-1234-5678", "1234 5678 9012", "2026-12-24", "", None]:
            with self.subTest(text=text):
                self.assertFalse(has_account_number(text))

    def test_비어_있으면_그대로(self):
        self.assertIsNone(mask_account_numbers(None))
        self.assertEqual(mask_account_numbers(""), "")


if __name__ == "__main__":
    unittest.main()
