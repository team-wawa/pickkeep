"""프론트가 보내는 행동·원본 수정 요청 모양. 응답 모양은 app/services/action_response.py.

칸 이름은 DB(docs/db-schema.sql) 칸 이름 그대로 받는다. 프론트는 src/api/actions.js 의 toServer() 가 바꿔 보낸다.
"""

from datetime import datetime as DateTime
from datetime import timedelta, timezone
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.ai import MAX_LEAD_TIME

KST = timezone(timedelta(hours=9))

ActionType = Literal[
    "submission",
    "payment",
    "refund",
    "ticketing",
    "event",
    "appointment",
    "expiry",
    "visit",
    "other",
]

# DB에서 null 이 될 수 없는 칸. PATCH 로 null 을 보내면 400
NOT_NULL_ACTION_FIELDS = {"title", "action_type", "all_day", "status", "edited_by_user", "requirements"}


class ActionUpdate(BaseModel):
    """PATCH /actions/{id}: 바꿀 칸만 보낸다. 예) {"status": "done"}"""

    model_config = ConfigDict(extra="forbid")  # 모르는 칸은 422 (오타를 바로 알 수 있게)

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    action_type: Optional[ActionType] = None
    datetime: Optional[DateTime] = None
    all_day: Optional[bool] = None
    location: Optional[str] = Field(default=None, max_length=300)
    status: Optional[Literal["todo", "done"]] = None
    edited_by_user: Optional[bool] = None
    capacity: Optional[int] = Field(default=None, ge=0)  # 참여 가능 인원. null 이면 제한 없음
    lead_time_minutes: Optional[int] = Field(default=None, ge=0, le=MAX_LEAD_TIME)
    lead_time_reason: Optional[str] = Field(default=None, max_length=300)
    requirements: Optional[list[str]] = None
    confidence: Optional[Literal["high", "medium", "low"]] = None

    @field_validator("datetime")
    @classmethod
    def _assume_kst(cls, value: Optional[DateTime]) -> Optional[DateTime]:
        """시간대 없이 오면 한국 시간으로 본다 (GET /actions 와 같은 규칙)."""
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=KST)
        return value

    def changes(self) -> dict:
        """보낸 칸만 DB에 넣을 수 있는 값으로 돌려준다 (날짜는 ISO 문자열)."""
        return self.model_dump(exclude_unset=True, mode="json")


class ActionCreate(ActionUpdate):
    """POST /captures/{id}/actions: 제목은 꼭, 나머지는 선택."""

    title: str = Field(min_length=1, max_length=200)
    action_type: ActionType = "other"


NOT_NULL_CAPTURE_FIELDS = {"title"}


class CaptureUpdate(BaseModel):
    """PATCH /captures/{id}: 원본 제목·설명·동네만 고친다. 예) {"title": "MT 공지"}"""

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    summary: Optional[str] = Field(default=None, max_length=2000)
    area_tag: Optional[str] = Field(default=None, max_length=50)

    def changes(self) -> dict:
        return self.model_dump(exclude_unset=True, mode="json")


class ShareCreate(BaseModel):
    """POST /captures/{id}/share: 계좌번호도 같이 보여 줄지. 예) {"include_account": true}"""

    model_config = ConfigDict(extra="forbid")

    include_account: bool = False

    def include_fields(self) -> dict:
        """shares.include_fields 에 넣을 값. 나중에 공유 항목이 늘면 여기에 칸을 더한다."""
        return {"account": self.include_account}


class ShareCheck(BaseModel):
    """POST /share/{token}/check: 공유받은 사람의 완료 체크. 예) {"action_id": "...", "nickname": "지민", "done": true}"""

    model_config = ConfigDict(extra="forbid")

    action_id: UUID
    nickname: str = Field(min_length=1, max_length=20)
    done: bool = True  # 체크를 풀면 false

    @field_validator("nickname")
    @classmethod
    def _strip_nickname(cls, value: str) -> str:
        """앞뒤 공백은 빼고, 공백만 있으면 422."""
        value = value.strip()
        if not value:
            raise ValueError("닉네임을 입력해 주세요.")
        return value


def _kst(value: Optional[DateTime]) -> Optional[DateTime]:
    """시간대 없이 오면 한국 시간으로 본다 (GET /actions·PATCH 와 같은 규칙)."""
    if value is not None and value.tzinfo is None:
        value = value.replace(tzinfo=KST)
    return value


class AppointmentCreate(BaseModel):
    """POST /appointments: 약속 1건 직접 등록. 예) {"title": "지민이랑 저녁", "datetime": "...", "area_tag": "성수"}"""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    datetime: DateTime
    all_day: bool = False
    area_tag: Optional[str] = Field(default=None, max_length=50)  # 동네 (저장 장소 추천용)
    location: Optional[str] = Field(default=None, max_length=300)

    @field_validator("datetime")
    @classmethod
    def _assume_kst(cls, value):
        return _kst(value)


CaptureCategory = Literal["notice", "chat", "gifticon", "ticket", "place", "other"]


class ManualQuickAction(BaseModel):
    """직접 입력의 실행 버튼 1개. 예) 기프티콘 쿠폰 번호 {"type": "copy", "label": "쿠폰 번호 복사", "value": "1234 5678"}"""

    model_config = ConfigDict(extra="forbid")

    type: Literal["link", "copy", "call"]
    label: str = Field(min_length=1, max_length=30)
    value: str = Field(min_length=1, max_length=300)


class ManualActionCreate(BaseModel):
    """직접 입력의 할 일 1개"""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    action_type: ActionType = "other"
    datetime: Optional[DateTime] = None
    all_day: bool = False
    location: Optional[str] = Field(default=None, max_length=300)  # 장소의 위치, 기프티콘의 사용처
    quick_actions: list[ManualQuickAction] = Field(default_factory=list, max_length=5)

    @field_validator("datetime")
    @classmethod
    def _assume_kst(cls, value):
        return _kst(value)


class ManualCaptureCreate(BaseModel):
    """POST /captures/manual: AI 분석이 실패한 캡처를 사람이 직접 정리해서 저장. 원본 1개 + 할 일 여러 개"""

    model_config = ConfigDict(extra="forbid")

    # 프론트가 보내지만 저장하지 않는다. 분석이 실패한 이미지는 서버에 올라가지 않아서,
    # 받은 경로를 그대로 쓰면 남의 이미지를 가리킬 수 있다 (PRD 12.5)
    image_path: Optional[str] = None
    category: CaptureCategory = "other"
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    organizer: Optional[str] = Field(default=None, max_length=100)  # 보낸 곳 (공지: 학생회·학과 등)
    area_tag: Optional[str] = Field(default=None, max_length=50)  # 동네 (장소를 저장 장소 탭에서 묶는 데 씀)
    actions: list[ManualActionCreate] = Field(default_factory=list, max_length=20)
