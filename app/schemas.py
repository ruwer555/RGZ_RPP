"""Pydantic-модели: что принимает и что возвращает API."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Status = Literal[
    "draft", "on_review", "revision", "checking", "signing",
    "opening", "opened", "rejected", "cancelled", "expired",
]
Currency = Literal["RUB", "USD", "EUR", "CNY"]
RiskLevel = Literal["low", "medium", "high"]

INN_PATTERN = r"^\d{10}$"  # ИНН юрлица: 10 цифр
ACCOUNT_PATTERN = r"^\d{20}$"  # номер счёта: 20 цифр


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    company_name: str = Field(min_length=1, max_length=200)
    inn: str = Field(pattern=INN_PATTERN)
    currency: Currency
    monthly_turnover: int = Field(gt=0, le=10**15)


class ActionRequest(BaseModel):
    """Тело действия. Все поля необязательные: каждое действие берёт свои."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    comment: str | None = Field(default=None, max_length=500)
    company_name: str | None = Field(default=None, min_length=1, max_length=200)
    inn: str | None = Field(default=None, pattern=INN_PATTERN)
    currency: Currency | None = None
    monthly_turnover: int | None = Field(default=None, gt=0, le=10**15)
    documents_complete: bool | None = None
    risk_level: RiskLevel | None = None
    requisites_ok: bool | None = None
    account_number: str | None = Field(default=None, pattern=ACCOUNT_PATTERN)


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    number: str
    status: Status
    created_at: datetime
    updated_at: datetime
    company_name: str
    inn: str
    currency: Currency
    monthly_turnover: int
    documents_complete: bool
    risk_level: RiskLevel | None
    requisites_ok: bool | None
    account_number: str | None


class ApplicationList(BaseModel):
    items: list[ApplicationOut]
    total: int


class ActionList(BaseModel):
    actions: list[str]


class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: uuid.UUID
    action: str
    from_status: Status | None
    to_status: Status
    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime


class Health(BaseModel):
    status: str
    db: str
