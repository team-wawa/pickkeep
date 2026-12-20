"""글 속 계좌번호 가리기 (#138).

공유 페이지는 로그인 없이 링크만 알면 누구나 본다. 계좌번호를 공유하지 않기로 했으면
복사 버튼뿐 아니라 제목·요약·메모 글 속에 섞인 계좌번호도 가려야 한다.
기준은 AI 후처리 계좌번호 검사(app/services/ai.py _check_account)와 같다: 숫자 10~16자리가 하이픈으로 이어진 덩어리.
전화번호(010-1234-5678, 02-123-4567 등)는 문의처라 가리지 않는다.
"""

import re

MASK = "***"

# 숫자로 시작해서 숫자로 끝나는, 숫자·하이픈 덩어리 (앞뒤에 다른 숫자가 붙어 있지 않은 것)
# 앞뒤에 하이픈이 붙어 있어도 잡는다. 예) "입금-352-1234-5678-91", "352-1234-5678-91-학생회" (#143 리뷰)
CHUNK = re.compile(r"(?<!\d)\d[\d-]{8,}\d(?!\d)")
# 전화번호 모양: 0으로 시작하는 2~3자리 - 3~4자리 - 4자리, 또는 하이픈 없는 휴대폰 번호
PHONE = re.compile(r"^(0\d{1,2}-\d{3,4}-\d{4}|01\d{8,9})$")


def _is_account_chunk(chunk: str) -> bool:
    """숫자 10~16자리 덩어리이고 전화번호 모양이 아니면 계좌번호로 본다."""
    digits = sum(c.isdigit() for c in chunk)
    return 10 <= digits <= 16 and not PHONE.match(chunk)


def _replace(match: re.Match) -> str:
    chunk = match.group(0)
    return MASK if _is_account_chunk(chunk) else chunk


def has_account_number(text: str | None) -> bool:
    """글에 계좌번호 덩어리가 들어 있는지. 복사 버튼 이름에 '계좌'가 없어도 값으로 알아보려고 쓴다."""
    return bool(text) and any(_is_account_chunk(m.group(0)) for m in CHUNK.finditer(text))


def mask_account_numbers(text: str | None) -> str | None:
    """글 속 계좌번호 덩어리를 ***로 바꾼다. 날짜(2026-12-19)·전화번호·짧은 숫자는 그대로."""
    if not text:
        return text
    return CHUNK.sub(_replace, text)
