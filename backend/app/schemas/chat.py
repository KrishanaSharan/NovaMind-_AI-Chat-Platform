from pydantic import BaseModel, ConfigDict
from typing import Optional


class ChatCreate(BaseModel):
    title: Optional[str] = "New Chat"


class MessageCreate(BaseModel):
    content: str
    provider: Optional[str] = "gemini"
    model: Optional[str] = "gemini-2.5-flash"


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
