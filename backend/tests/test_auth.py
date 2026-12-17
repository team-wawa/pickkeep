"""로그인 토큰 확인(app/auth.py) 테스트. Supabase에 실제로 요청하지 않고 가짜 연결로 확인한다.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from app import auth


class FakeAuth:
    """Supabase 연결의 auth 부분 흉내. 정해 둔 토큰만 통과시킨다."""

    def __init__(self, valid_token="good-token", user_id="user-123", error=False):
        self.valid_token = valid_token
        self.user_id = user_id
        self.error = error

    def get_user(self, token):
        if self.error:
            raise RuntimeError("Supabase 연결 오류")
        if token == self.valid_token:
            return SimpleNamespace(user=SimpleNamespace(id=self.user_id))
        return SimpleNamespace(user=None)


def fake_client(**kwargs):
    return SimpleNamespace(auth=FakeAuth(**kwargs))


class GetUserIdTest(unittest.TestCase):
    def run_auth(self, header, use_db=True, **client_kwargs):
        with patch.object(auth.config, "USE_DB", use_db), patch.object(
            auth, "get_client", lambda: fake_client(**client_kwargs)
        ):
            return auth.get_user_id(header)

    def assert_401(self, header, **kwargs):
        with self.assertRaises(HTTPException) as ctx:
            self.run_auth(header, **kwargs)
        self.assertEqual(ctx.exception.status_code, 401)

    def test_올바른_토큰이면_사용자_id(self):
        self.assertEqual(self.run_auth("Bearer good-token"), "user-123")

    def test_Bearer_대소문자는_상관없음(self):
        self.assertEqual(self.run_auth("bearer good-token"), "user-123")

    def test_토큰이_없으면_401(self):
        self.assert_401(None)

    def test_Bearer_형식이_아니면_401(self):
        self.assert_401("good-token")

    def test_Bearer_뒤가_비어_있으면_401(self):
        self.assert_401("Bearer ")

    def test_틀린_토큰이면_401(self):
        self.assert_401("Bearer bad-token")

    def test_Supabase_오류도_401(self):
        self.assert_401("Bearer good-token", error=True)

    def test_Supabase_설정이_없으면_확인_건너뜀(self):
        self.assertIsNone(self.run_auth(None, use_db=False))


if __name__ == "__main__":
    unittest.main()
