"""AI 오류 안내(app/services/ai_errors.py) 테스트.
backend 폴더에서: python -m unittest discover -s tests"""

import unittest

from app.services.ai_errors import (
    BUSY_MESSAGE,
    CONFIG_MESSAGE,
    QUOTA_MESSAGE,
    UNKNOWN_MESSAGE,
    to_http_error,
)

# 실제 로그에 찍힌 구글 오류 원문 (일부)
QUOTA_TEXT = (
    "429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota', "
    "'status': 'RESOURCE_EXHAUSTED'}}"
)


class FakeApiError(Exception):
    """google.genai.errors.APIError 흉내: code 에 HTTP 상태 코드"""

    def __init__(self, code, message=""):
        super().__init__(message)
        self.code = code


class AiErrorTest(unittest.TestCase):
    def check(self, error, status, message):
        http = to_http_error(error)
        self.assertEqual((http.status_code, http.detail), (status, message))

    def test_사용량_초과는_429_안내(self):
        self.check(FakeApiError(429, QUOTA_TEXT), 429, QUOTA_MESSAGE)

    def test_코드가_없어도_RESOURCE_EXHAUSTED면_사용량_초과(self):
        self.check(RuntimeError(QUOTA_TEXT), 429, QUOTA_MESSAGE)

    def test_키_문제는_503_설정_안내(self):
        self.check(FakeApiError(401, "API_KEY_INVALID"), 503, CONFIG_MESSAGE)
        self.check(FakeApiError(403, "PERMISSION_DENIED"), 503, CONFIG_MESSAGE)

    def test_구글_서버_오류는_503_바빠요(self):
        self.check(FakeApiError(503, "UNAVAILABLE"), 503, BUSY_MESSAGE)
        self.check(FakeApiError(500, "INTERNAL"), 503, BUSY_MESSAGE)

    def test_그_밖은_500(self):
        self.check(RuntimeError("뭔가 이상함"), 500, UNKNOWN_MESSAGE)

    def test_안내에는_구글_원문이_들어가지_않는다(self):
        for error in [FakeApiError(429, QUOTA_TEXT), RuntimeError("secret project 123")]:
            with self.subTest(error=str(error)[:20]):
                detail = to_http_error(error).detail
                self.assertNotIn("RESOURCE_EXHAUSTED", detail)
                self.assertNotIn("secret", detail)


if __name__ == "__main__":
    unittest.main()
