import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


# Base fields shared across creation and responses
class UserBase(BaseModel):
    user_name: str = Field(..., description="username")
    email: EmailStr


# Used for registration/creation (Incoming Request)
class UserCreate(UserBase):
    password: str = Field(..., min_length=8, description="password")


class UserUpdate(BaseModel):
    user_name: str | None = Field(None, description="username")


class UserChangePassword(BaseModel):
    old_password: str = Field(..., min_length=8, description="enter old password")
    new_password: str = Field(..., min_length=8, description="enter new password")


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, description="password")


class TokenResponse(BaseModel):
    id: uuid.UUID
    email: str


class VerifyEmailRequest(BaseModel):
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")


class ResendOTPRequest(BaseModel):
    email: EmailStr


class MessageResponse(BaseModel):
    message: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=16)
    new_password: str = Field(..., min_length=8, description="enter new password")


# Used for API responses (Outgoing Data)
class UserResponse(UserBase):
    id: uuid.UUID
    is_deleted: bool
    is_admin: bool
    created_at: datetime

    model_config = {
        "from_attributes": True,
        "extra": "forbid",
        "str_strip_whitespace": True,
    }
