"""웹 푸시 구독 요청 모양. 브라우저 PushSubscription.toJSON() 을 그대로 보내면 된다."""

import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PushKeys(BaseModel):
    p256dh: str = Field(min_length=1)
    auth: str = Field(min_length=1)


class PushSubscriptionCreate(BaseModel):
    """POST /push-subscriptions

    - 웹 푸시: {"endpoint": "...", "keys": {"p256dh": "...", "auth": "..."}} (+ 선택 "email")
    - 이메일만: {"email": "a@example.com"}
    """

    # toJSON() 에 같이 오는 expirationTime 같은 칸은 무시한다
    model_config = ConfigDict(extra="ignore")

    endpoint: Optional[str] = Field(default=None, max_length=2000)
    keys: Optional[PushKeys] = None
    email: Optional[str] = Field(default=None, max_length=254)

    @field_validator("endpoint")
    @classmethod
    def _https_only(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not value.startswith("https://"):
            raise ValueError("endpoint 는 https 주소여야 해요.")
        return value

    @field_validator("email")
    @classmethod
    def _email_format(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if not EMAIL_PATTERN.match(value):
            raise ValueError("이메일 형식이 올바르지 않아요.")
        return value

    @model_validator(mode="after")
    def _push_or_email(self):
        if (self.endpoint is None) != (self.keys is None):
            raise ValueError("endpoint 와 keys 는 같이 보내 주세요.")
        if self.endpoint is None and self.email is None:
            raise ValueError("웹 푸시 구독 정보나 이메일 중 하나는 보내 주세요.")
        return self


class PushSubscriptionDelete(BaseModel):
    """DELETE /push-subscriptions: 알림 끄기"""

    endpoint: str = Field(min_length=1, max_length=2000)
