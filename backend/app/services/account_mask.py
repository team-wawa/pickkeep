"""글 속 계좌번호 가리기 (#138).

공유 페이지는 로그인 없이 링크만 알면 누구나 본다. 계좌번호를 공유하지 않기로 했으면
복사 버튼뿐 아니라 제목·요약·메모 글 속에 섞인 계좌번호도 가려야 한다.
기준은 AI 후처리 계좌번호 검사(app/services/ai.py _check_account)와 같다: 숫자 10~16자리가 하이픈으로 이어진 덩어리.
전화번호(010-1234-5678, 02-123-4567 등)는 문의처라 가리지 않는다.
"""

import re

MASK = "***"

# 숫자로 시작해서 숫자로 끝나는, 숫자·하이픈 덩어리 (앞뒤에 다른 숫자가 붙어 있지 않은 것)
CHUNK = re.compile(r"(?<![\d-])\d[\d-]{8,}\d(?![\d-])")
# 전화번호 모양: 0으로 시작하는 2~3자리 - 3~4자리 - 4자리, 또는 하이픈 없는 휴대폰 번호
PHONE = re.compile(r"^(0\d{1,2}-\d{3,4}-\d{4}|01\d{8,9})$")


def _replace(match: re.Match) -> str:
    chunk = match.group(0)
    digits = sum(c.isdigit() for c in chunk)
    if not 10 <= digits <= 16 or PHONE.match(chunk):
        return chunk
    return MASK


def mask_account_numbers(text: str | None) -> str | None:
    """글 속 계좌번호 덩어리를 ***로 바꾼다. 날짜(2026-12-19)·전화번호·짧은 숫자는 그대로."""
    if not text:
        return text
    return CHUNK.sub(_replace, text)
