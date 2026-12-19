"""기간 조회(from ~ to)에 쓰는 날짜 범위 읽기·검사."""

from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))

# 한 번에 조회할 수 있는 최대 기간 (한 번에 너무 많이 읽지 않게)
# 쿠폰 보관함이 지난 90일 ~ 앞으로 365일(기프티콘 유효기간 1년)을 한 번에 읽어서 500일로 둔다 (#110)
MAX_RANGE_DAYS = 500


def parse_datetime(value: str, name: str) -> datetime:
    """ISO 8601 문자열을 시간대가 있는 datetime 으로 읽는다. 시간대가 없으면 한국 시간으로 본다."""
    if not value or not value.strip():
        raise ValueError(f"{name} 값이 필요해요.")
    text = value.strip()
    # 브라우저 toISOString() 은 끝이 Z(UTC)라서, 파이썬이 읽을 수 있는 +00:00 으로 바꾼다
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        raise ValueError(f"{name} 날짜 형식이 올바르지 않아요: {value}")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    return dt


def parse_range(from_value: str, to_value: str) -> tuple[datetime, datetime]:
    """from ~ to 를 읽고 검사한다. from 은 포함, to 는 포함하지 않는다.

    - from 이 to 보다 늦거나 같으면 오류
    - 기간이 MAX_RANGE_DAYS 일을 넘으면 오류 (한 번에 너무 많이 읽지 않게)
    """
    start = parse_datetime(from_value, "from")
    end = parse_datetime(to_value, "to")
    if start >= end:
        raise ValueError("from 은 to 보다 앞선 날짜여야 해요.")
    if end - start > timedelta(days=MAX_RANGE_DAYS):
        raise ValueError(f"한 번에 {MAX_RANGE_DAYS}일까지만 조회할 수 있어요.")
    return start, end
