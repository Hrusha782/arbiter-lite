from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MODES = ("quick", "study", "idea", "research", "planned")
Mode = Literal["quick", "study", "idea", "research", "planned"]
Domain = Literal["dev", "ops", "research", "media"]


class RouteRequest(BaseModel):
    request: str = Field(min_length=1, max_length=4000)


class RouteResult(BaseModel):
    ok: bool
    choice: Mode
    probabilities: dict[Mode, float]
    domains: list[Domain]
    backend: Literal["rules", "laya", "rules-fallback"]


class ChatCreate(BaseModel):
    title: str = Field(default="New chat", min_length=1, max_length=200)


class ChatView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class MessageView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chat_id: int
    role: Literal["user", "assistant"]
    content: str
    reply_to_id: int | None
    superseded: bool
    route: Mode | None
    domains: list[Domain] | None
    router_backend: str | None
    created_at: datetime


class MessagePair(BaseModel):
    user: MessageView
    assistant: MessageView


class ClearResult(BaseModel):
    superseded: int
