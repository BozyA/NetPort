"""Pydantic request/response schemas."""
from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=4)


class UserCreate(BaseModel):
    name: str = Field(min_length=1)
    password: str = ""
    profile: str = "default"
    comment: str = ""
    limit_uptime: str = ""
    disabled: bool = False


class UserUpdate(BaseModel):
    password: str | None = None
    profile: str | None = None
    comment: str | None = None
    limit_uptime: str | None = None
    disabled: bool | None = None


class RouterConfigIn(BaseModel):
    name: str = "MikroTik"
    host: str
    username: str
    password: str = ""
    port: int = 8728
    use_ssl: bool = False
    dns_name: str = ""
    currency: str = "$"


class VoucherGenerate(BaseModel):
    profile: str
    quantity: int = Field(ge=1, le=500)
    price: float = 0.0
    comment: str = ""
    # generation options
    char_type: str = "lower"  # lower | upper | numbers | mixed
    length: int = Field(default=6, ge=3, le=16)
    prefix: str = ""
    same_user_pass: bool = True  # username == password (single-field voucher)
    limit_uptime: str = ""  # e.g. 1h, 1d, 1w
