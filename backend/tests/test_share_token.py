"""공유 링크 토큰·주소(app/services/share_token.py) 테스트.
backend 폴더에서: python -m unittest discover -s tests"""

import re
import unittest
from unittest.mock import patch

from app import config
from app.services.share_token import new_token, share_url


class ShareTokenTest(unittest.TestCase):
    def test_토큰은_충분히_길고_주소에_쓸_수_있는_글자만(self):
        token = new_token()
        self.assertGreaterEqual(len(token), 20)
        self.assertRegex(token, r"^[A-Za-z0-9_-]+$")

    def test_토큰은_매번_다르다(self):
        tokens = {new_token() for _ in range(100)}
        self.assertEqual(len(tokens), 100)

    def test_주소는_프론트_공유_열람_화면(self):
        with patch.object(config, "FRONTEND_ORIGINS", ["https://chaldak.vercel.app", "http://localhost:5173"]):
            self.assertEqual(share_url("abc"), "https://chaldak.vercel.app/s/abc")

    def test_프론트_주소_끝의_슬래시는_뺀다(self):
        with patch.object(config, "FRONTEND_ORIGINS", ["http://localhost:5173/"]):
            self.assertEqual(share_url("abc"), "http://localhost:5173/s/abc")

    def test_토큰_모양이_주소에_그대로_들어간다(self):
        token = new_token()
        self.assertTrue(re.search(rf"/s/{re.escape(token)}$", share_url(token)))


if __name__ == "__main__":
    unittest.main()
