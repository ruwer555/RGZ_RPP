"""Таблицы базы данных."""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Sequence,
    String,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.states import STATE_CLASSES


class Base(DeclarativeBase):
    pass


# Счётчик для человекочитаемого номера: AO-000001, AO-000002, ...
number_seq = Sequence("application_number_seq", metadata=Base.metadata)

allowed_statuses = ", ".join(f"'{code}'" for code in STATE_CLASSES)


class Application(Base):
    """Заявка на открытие счёта."""

    __tablename__ = "account_applications"
    __table_args__ = (
        CheckConstraint(f"status IN ({allowed_statuses})", name="check_status"),
    )

    # Служебные поля
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    number: Mapped[str] = mapped_column(String(20), unique=True)
    status: Mapped[str] = mapped_column(String(20), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Поля предметной области. Mapped[str] = NOT NULL, "| None" = может быть пустым
    company_name: Mapped[str] = mapped_column(String(200))
    inn: Mapped[str] = mapped_column(String(10))
    currency: Mapped[str] = mapped_column(String(3))
    monthly_turnover: Mapped[int] = mapped_column(BigInteger)
    documents_complete: Mapped[bool] = mapped_column(default=False)
    risk_level: Mapped[str | None] = mapped_column(String(10))  # ветка комплаенса
    requisites_ok: Mapped[bool | None]  # ветка бэк-офиса
    account_number: Mapped[str | None] = mapped_column(String(20))


class History(Base):
    """История действий. Записи только добавляются."""

    __tablename__ = "application_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("account_applications.id"), index=True
    )
    action: Mapped[str] = mapped_column(String(50))
    from_status: Mapped[str | None] = mapped_column(String(20))  # NULL при создании
    to_status: Mapped[str] = mapped_column(String(20))
    actor_role: Mapped[str] = mapped_column(String(20))
    actor: Mapped[str]
    comment: Mapped[str | None]
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
