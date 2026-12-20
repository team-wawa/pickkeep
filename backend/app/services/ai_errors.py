"""AI(Gemini) 호출 오류 → 사용자에게 보여 줄 짧은 안내 (#112).

구글 오류 원문에는 프로젝트 정보·사용량 같은 내부 내용이 들어 있어서 화면에 그대로 보내지 않는다.
원문은 서버 로그에만 남긴다.
"""

from fastapi import HTTPException

QUOTA_MESSAGE = "오늘 AI 분석 사용량이 다 찼어요. 잠시 뒤 다시 하거나 직접 입력해 주세요."
BUSY_MESSAGE = "AI 서버가 바빠요. 잠시 뒤 다시 해 주세요."
CONFIG_MESSAGE = "AI 설정에 문제가 있어요. 관리자에게 알려 주세요."
UNKNOWN_MESSAGE = "분석 중 오류가 났어요. 잠시 뒤 다시 해 주세요."


def _status_code(error: Exception) -> int | None:
    """google-genai 오류(errors.APIError)는 code 에 HTTP 상태 코드를 담는다. 없으면 None."""
    for name in ("code", "status_code"):
        value = getattr(error, name, None)
        if isinstance(value, int):
            return value
    return None


def is_busy(error: Exception) -> bool:
    """구글 서버 과부하·일시 오류(500, 503 등)인지. 잠깐 뒤 다시 부르면 풀릴 수 있는 오류다.

    사용량 초과(429)·키 문제(401, 403)는 다시 불러도 안 풀리므로 아니라고 본다.
    """
    code = _status_code(error)
    if code is not None:
        return code >= 500
    return "UNAVAILABLE" in str(error)


def to_http_error(error: Exception) -> HTTPException:
    """AI 오류를 종류별 안내로 바꾼다.

    - 사용량 초과(429, RESOURCE_EXHAUSTED) → 429
    - 키가 틀리거나 권한 없음(401, 403) → 503 (사용자가 고칠 수 없는 서버 설정 문제)
    - 구글 서버 과부하·일시 오류(500, 503 등) → 503
    - 그 밖 → 500
    """
    code = _status_code(error)
    text = str(error)
    if code == 429 or "RESOURCE_EXHAUSTED" in text:
        return HTTPException(429, QUOTA_MESSAGE)
    if code in (401, 403) or "API_KEY_INVALID" in text or "PERMISSION_DENIED" in text:
        return HTTPException(503, CONFIG_MESSAGE)
    if (code is not None and code >= 500) or "UNAVAILABLE" in text:
        return HTTPException(503, BUSY_MESSAGE)
    return HTTPException(500, UNKNOWN_MESSAGE)
