"""스크린샷이나 붙여넣은 글을 AI로 분석해서 docs/ai-output-format.md 형식의 dict 를 돌려준다."""

import copy
import json
import re
import time
from datetime import datetime, timedelta, timezone

from app import config
from app.prompts import ANALYZE_PROMPT
from app.services.ai_errors import is_busy
from app.services.mock import MOCK_RESULT
from app.schemas import AnalyzeResult

KST = timezone(timedelta(hours=9))

# AI가 lead_time 을 안 주거나 이상한 값을 줬을 때 쓰는 기본값 (분)
DEFAULT_LEAD_TIME = {
    "submission": 4320,   # 3일 전
    "payment": 1440,      # 1일 전
    "refund": 2880,       # 2일 전
    "ticketing": 10,      # 10분 전
    "event": 1440,        # 1일 전
    "appointment": 120,   # 2시간 전
    "expiry": 4320,       # 3일 전
    "visit": None,        # 날짜 없는 장소 방문은 알림 없음
    "other": 1440,        # 1일 전
}

# 구글 서버가 바쁠 때(503) 다시 부르기 전에 기다릴 시간 (초). 2번까지 다시 부른다
BUSY_RETRY_WAITS = (2, 5)

# 이보다 큰 lead_time 은 잘못 나온 값으로 본다 (분)
MAX_LEAD_TIME = 365 * 24 * 60  # 1년

# 계좌번호에서 숫자와 하이픈이 이어진 부분
ACCOUNT_CHUNK = re.compile(r"[0-9-]+")

# 후처리 전 AI 원본 응답을 담아 두는 키. 저장용이라 프론트에 돌려주기 전에 뺀다
AI_RAW_KEY = "_ai_raw"


def analyze_image(image_bytes: bytes, mime_type: str) -> dict:
    """스크린샷 1장을 분석한다."""
    if config.USE_MOCK:
        return copy.deepcopy(MOCK_RESULT)

    from google.genai import types

    return _analyze(types.Part.from_bytes(data=image_bytes, mime_type=mime_type))


def analyze_text(text: str) -> dict:
    """붙여넣은 글을 분석한다. 이미지와 같은 프롬프트·후처리를 쓴다."""
    if config.USE_MOCK:
        return copy.deepcopy(MOCK_RESULT)

    return _analyze(f"[붙여넣은 글]\n{text}\n[붙여넣은 글 끝]")


def _analyze(content) -> dict:
    """content(이미지 또는 글)를 AI에 보내고 후처리한 결과를 돌려준다."""
    # 키가 있을 때만 불러온다 (키 없이도 서버가 뜨게)
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=config.GEMINI_API_KEY)
    today = datetime.now(KST).strftime("%Y-%m-%d (%a)")

    thinking = (
        types.ThinkingConfig(thinking_level=config.GEMINI_THINKING_LEVEL.upper())
        if config.GEMINI_THINKING_LEVEL
        else None
    )
    attempt = 0

    def ask() -> str:
        # 구글 서버가 바쁘다(503)고 하면 잠깐 기다렸다 다시 부른다. 사용량 초과(429)는 기다려도 안 풀려서 바로 실패
        return _retry_when_busy(call)

    def call() -> str:
        nonlocal attempt
        attempt += 1
        started = time.perf_counter()
        try:
            response = client.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=[content, ANALYZE_PROMPT.format(today=today)],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=AnalyzeResult,  # 필드 누락·형식 깨짐 방지
                    thinking_config=thinking,
                ),
            )
        finally:
            # 분석이 느릴 때 어디서 걸리는지 Render 로그에서 보려고 남긴다
            print(
                f"[AI 시간] {attempt}번째 호출 {time.perf_counter() - started:.1f}초 "
                f"(모델 {config.GEMINI_MODEL}, thinking {config.GEMINI_THINKING_LEVEL or '기본'})"
            )
        usage = getattr(response, "usage_metadata", None)
        if usage:
            print(
                f"[AI 토큰] 입력 {usage.prompt_token_count} · 생각 {usage.thoughts_token_count} "
                f"· 답 {usage.candidates_token_count}"
            )
        return response.text

    result = _parse_with_retry(ask)
    raw = copy.deepcopy(result)  # 후처리로 바뀌기 전 그대로 (디버깅·정확도 평가용)
    result = _normalize(result)
    result[AI_RAW_KEY] = raw
    return result


def _retry_when_busy(call, waits=BUSY_RETRY_WAITS, sleep=time.sleep):
    """call() 이 구글 서버 과부하(503 등)로 실패하면 waits 초씩 기다렸다 다시 부른다."""
    for wait in waits:
        try:
            return call()
        except Exception as e:
            if not is_busy(e):
                raise
            print(f"[AI 재시도] 구글 서버가 바빠서 {wait}초 뒤 다시 불러요")
            sleep(wait)
    return call()  # 마지막 시도. 또 실패하면 그대로 던져서 "AI 서버가 바빠요" 안내가 나간다


def _parse_with_retry(ask) -> dict:
    """ask() 로 AI 답을 받아 JSON 으로 읽는다. 안 읽히면 한 번만 다시 물어본다."""
    try:
        return _parse_json(ask())
    except ValueError:
        pass
    try:
        return _parse_json(ask())
    except ValueError as e:
        raise ValueError("분석에 실패했어요. 직접 입력해 주세요.") from e


def _parse_json(text: str) -> dict:
    text = (text or "").strip()
    # 혹시 ```json ... ``` 으로 감싸서 오면 벗겨낸다
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"AI 응답이 JSON 형식이 아닙니다: {e}") from e


def _normalize(result: dict, now: datetime | None = None) -> dict:
    """빠진 필드를 채우고, AI가 틀렸을 만한 값을 걸러낸다."""
    now = now or datetime.now(KST)
    result.setdefault("source", {})
    result.setdefault("actions", [])
    result.setdefault("warnings", [])
    result["source"].setdefault("area_tag", None)

    for action in result["actions"]:
        action_type = action.get("action_type") or "other"
        if action_type not in DEFAULT_LEAD_TIME:
            action_type = "other"
        action["action_type"] = action_type

        # 날짜 검사를 먼저 한다. 읽을 수 없는 날짜는 여기서 비워지므로 알림 시간 계산보다 앞에 둔다
        _check_date(action, result["warnings"], now)
        _expiry_as_all_day(action)

        lead = action.get("lead_time_minutes")
        if action_type == "visit" or not action.get("datetime"):
            # 날짜가 없으면 알릴 시각도 없다
            action["lead_time_minutes"] = None
            if not action.get("lead_time_reason"):
                action["lead_time_reason"] = "날짜가 없어 알림 없음"
        elif (
            isinstance(lead, bool)
            or not isinstance(lead, (int, float))
            or lead < 0
            or lead > MAX_LEAD_TIME
        ):
            action["lead_time_minutes"] = DEFAULT_LEAD_TIME[action_type]
            if not action.get("lead_time_reason"):
                action["lead_time_reason"] = "기본 알림 시점"

        action.setdefault("datetime", None)
        action.setdefault("all_day", False)
        action.setdefault("location", None)
        action.setdefault("evidence", "")
        action.setdefault("confidence", "medium")
        action.setdefault("lead_time_reason", "")
        action.setdefault("quick_actions", [])
        action.setdefault("requirements", [])

        _check_account(action, result["warnings"])

    _drop_year_guess_warnings(result, now)
    return result


def _expiry_as_all_day(action: dict) -> None:
    """유효기간이 날짜만 있는 쿠폰은 직접 등록한 쿠폰과 같게 맞춘다: 종일 + 기본 알림 시점(3일 전).

    AI는 시각 없는 마감을 23:59 로 주고 알림 시점도 제각각 정해서, 그대로 두면 "전날 23:59" 같은
    한밤중 알림이 잡힌다. 종일로 바꾸면 DB(compute_notify_at)가 09:00 기준으로 계산한다.
    "오늘 18시까지"처럼 시각이 적힌 쿠폰은 AI가 준 값을 그대로 둔다.
    _check_date 뒤에 부른다 (읽을 수 없는 날짜는 이미 비워져 있고, 시간대도 붙어 있다).
    """
    if action["action_type"] != "expiry" or not action.get("datetime"):
        return
    local = datetime.fromisoformat(str(action["datetime"]).replace("Z", "+00:00")).astimezone(KST)
    if not action.get("all_day") and (local.hour, local.minute) != (23, 59):
        return
    action["all_day"] = True
    action["lead_time_minutes"] = DEFAULT_LEAD_TIME["expiry"]
    action["lead_time_reason"] = "기본 알림 시점"


YEAR_GUESS = re.compile(r"연도|년도")


def _drop_year_guess_warnings(result: dict, now: datetime) -> None:
    """'연도가 없어 추정했어요' 같은 AI 경고는 날짜가 모두 올해이면 뺀다.
    카톡 공지는 대부분 연도가 없어서 그대로 두면 거의 모든 원본에 노란 경고가 뜬다.
    내년으로 넘어간 날짜가 있으면 지난 일정일 수도 있어 애매하니 남긴다."""
    for action in result["actions"]:
        value = action.get("datetime")
        if not value:
            continue
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=KST)
        if dt.astimezone(KST).year != now.year:
            return
    result["warnings"] = [
        w for w in result["warnings"] if not (isinstance(w, str) and YEAR_GUESS.search(w))
    ]


def _check_date(action: dict, warnings: list, now: datetime) -> None:
    """날짜가 이미 지났거나 1년 넘게 남았으면 경고를 넣고 신뢰도를 낮춘다."""
    value = action.get("datetime")
    if not value:
        return

    title = action.get("title") or "행동"
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))  # 끝의 Z(UTC)도 읽게 (Python 3.10 대비)
    except (TypeError, ValueError):
        # 날짜로 읽을 수 없는 값은 비워 둔다 (그대로 두면 DB 저장이 실패한다)
        action["datetime"] = None
        action["confidence"] = "low"
        warnings.append(f"'{title}'의 날짜를 읽지 못했어요. 직접 확인해 주세요.")
        return
    if dt.tzinfo is None:
        # 시간대가 없으면 한국 시간으로 보고 +09:00 을 붙여서 다시 써 둔다 (#136)
        # 그대로 두면 DB(timestamptz)가 UTC 로 받아들여 9시간 밀려 저장되고 알림도 늦어진다
        dt = dt.replace(tzinfo=KST)
        action["datetime"] = dt.isoformat()

    if action.get("all_day"):
        is_past = dt.astimezone(KST).date() < now.date()  # 종일 일정은 날짜만 비교
    else:
        is_past = dt < now

    if is_past:
        reason = "이미 지났어요"
    elif dt > now + timedelta(days=365):
        reason = "1년 넘게 남았어요"
    else:
        return

    action["confidence"] = "low"
    warnings.append(f"'{title}'의 날짜({dt:%Y-%m-%d})가 {reason}. 날짜를 확인해 주세요.")


def _check_account(action: dict, warnings: list) -> None:
    """계좌번호 복사 값에 숫자 10~16자리가 이어진 부분이 없으면 신뢰도를 낮춘다."""
    for quick in action.get("quick_actions") or []:
        if quick.get("type") != "copy" or "계좌" not in (quick.get("label") or ""):
            continue

        # "제주은행 000-00-000000 학생회" 처럼 은행·예금주가 같이 오므로 숫자 덩어리만 본다
        chunks = ACCOUNT_CHUNK.findall(quick.get("value") or "")
        if any(10 <= sum(c.isdigit() for c in chunk) <= 16 for chunk in chunks):
            continue

        action["confidence"] = "low"
        title = action.get("title") or "행동"
        warnings.append(f"'{title}'의 계좌번호가 정확하지 않을 수 있어요. 원본과 비교해 주세요.")
