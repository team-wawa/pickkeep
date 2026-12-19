"""동네 이름 비교(app/services/area.py) 테스트.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest

from app.services.area import area_key


class AreaKeyTest(unittest.TestCase):
    def test_끝의_동과_역을_뗀다(self):
        for name in ["성수", "성수동", "성수역", " 성수 ", "성수 동"]:
            with self.subTest(name=name):
                self.assertEqual(area_key(name), "성수")

    def test_떼고_한_글자만_남으면_그대로(self):
        self.assertEqual(area_key("명동"), "명동")
        self.assertEqual(area_key("역삼"), "역삼")

    def test_역_앞의_동은_한_번만_뗀다(self):
        # "망원동역" 같은 경우도 망원으로
        self.assertEqual(area_key("망원동역"), "망원")

    def test_다른_이름은_그대로(self):
        self.assertEqual(area_key("제주시청"), "제주시청")
        self.assertEqual(area_key("홍대"), "홍대")

    def test_비어_있으면_None(self):
        for name in [None, "", "   "]:
            with self.subTest(name=name):
                self.assertIsNone(area_key(name))


if __name__ == "__main__":
    unittest.main()
