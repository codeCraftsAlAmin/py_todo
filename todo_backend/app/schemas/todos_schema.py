import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class TodoStatus(str, Enum):
    RUNNING = "RUNNING"
    PENDING = "PENDING"
    COMPLETE = "COMPLETE"
    CANCELLED = "CANCELLED"


# Base fields shared across creation and responses
class TodoBase(BaseModel):
    title: str = Field(..., description="title")
    description: str | None = Field(None, description="describe your task")
    status: TodoStatus = TodoStatus.PENDING


class TodoCreate(TodoBase):
    pass


class UpdateTodo(BaseModel):
    title: str | None = Field(None, description="title your todo")
    description: str | None = Field(None, description="describe your task")
    status: TodoStatus | None = Field(None, description="status your todo")


class TodoResponse(TodoBase):
    id: uuid.UUID
    user_id: uuid.UUID
    is_deleted: bool
    created_at: datetime

    # class TodoListResponse(BaseModel):
    #     items: list[TodoResponse]

    model_config = {
        "from_attributes": True,
        "extra": "forbid",
        "str_strip_whitespace": True,
    }


# Used for API responses (Outgoing Data)
