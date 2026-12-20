"""Эндпоинты приложения."""

import uuid
from datetime import datetime

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from app.database import engine, get_db
from app.errors import AppError
from app.models import Application, History, number_seq
from app.schemas import (
    ActionList,
    ActionRequest,
    ApplicationCreate,
    ApplicationList,
    ApplicationOut,
    Health,
    HistoryOut,
    Status,
)
from app.states import get_state

app = FastAPI(title="Открытие счетов юрлицам")

URL = "/api/v1/account-applications"


# ---------- Все ошибки в одном формате {"error": ..., "detail": ...} ----------

def error_response(status_code, error, detail):
    return JSONResponse({"error": error, "detail": detail}, status_code=status_code)


@app.exception_handler(AppError)
def handle_app_error(request: Request, exc: AppError):
    return error_response(exc.status_code, exc.error, exc.detail)


@app.exception_handler(RequestValidationError)
def handle_validation_error(request: Request, exc: RequestValidationError):
    parts = []
    for item in exc.errors():
        place = ".".join(str(x) for x in item["loc"])
        parts.append(f"{place}: {item['msg']}")
    return error_response(422, "validation_error", "; ".join(parts))


@app.exception_handler(HTTPException)
def handle_http_error(request: Request, exc: HTTPException):
    return error_response(exc.status_code, "http_error", str(exc.detail))


@app.exception_handler(Exception)
def handle_unknown_error(request: Request, exc: Exception):
    return error_response(500, "internal_error", "Внутренняя ошибка сервера")


# ---------- Вспомогательная функция ----------

def find_application(db, application_id, lock=False):
    # lock=True блокирует строку до конца транзакции, чтобы две параллельные
    # проверки не затёрли результат друг друга
    application = db.get(Application, application_id, with_for_update=lock)
    if application is None:
        raise AppError(404, "not_found", "Заявка не найдена")
    return application


# ---------- Эндпоинты ----------

@app.post(URL, status_code=201, response_model=ApplicationOut)
def create_application(
    body: ApplicationCreate,
    x_role: str = Header(),
    x_actor: str = Header(),
    db: Session = Depends(get_db),
):
    if x_role != "client":
        raise AppError(403, "forbidden", "Создать заявку может только client")

    number = db.scalar(select(number_seq.next_value()))
    application = Application(
        number=f"AO-{number:06d}", status="draft", **body.model_dump()
    )
    db.add(application)
    db.flush()  # чтобы появился application.id
    db.add(History(
        application_id=application.id,
        action="create",
        from_status=None,
        to_status="draft",
        actor_role=x_role,
        actor=x_actor,
    ))
    db.commit()
    db.refresh(application)
    return application


@app.get(URL, response_model=ApplicationList)
def list_applications(
    status: list[Status] | None = Query(None),
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    company_name: str | None = None,
    inn: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    filters = []
    if status:
        filters.append(Application.status.in_(status))
    if created_from:
        filters.append(Application.created_at >= created_from)
    if created_to:
        filters.append(Application.created_at <= created_to)
    if company_name:
        filters.append(Application.company_name.icontains(company_name, autoescape=True))
    if inn:
        filters.append(Application.inn == inn)

    total = db.scalar(select(func.count()).select_from(Application).where(*filters))
    query = (
        select(Application)
        .where(*filters)
        .order_by(Application.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return {"items": db.scalars(query).all(), "total": total}


@app.get(URL + "/{application_id}", response_model=ApplicationOut)
def get_application(application_id: uuid.UUID, db: Session = Depends(get_db)):
    return find_application(db, application_id)


@app.get(URL + "/{application_id}/actions", response_model=ActionList)
def get_actions(
    application_id: uuid.UUID,
    x_role: str = Header(),
    db: Session = Depends(get_db),
):
    application = find_application(db, application_id)
    state = get_state(application.status)
    return {"actions": state.available_actions(x_role)}


@app.post(URL + "/{application_id}/actions/{action}", response_model=ApplicationOut)
def perform_action(
    application_id: uuid.UUID,
    action: str,
    body: ActionRequest | None = None,
    x_role: str = Header(),
    x_actor: str = Header(),
    db: Session = Depends(get_db),
):
    body = body or ActionRequest()

    # Всё ниже выполняется в одной транзакции: до commit() в БД ничего не попадёт
    application = find_application(db, application_id, lock=True)
    old_status = application.status
    state = get_state(old_status)
    application.status = state.perform(action, x_role, application, body)

    db.add(History(
        application_id=application.id,
        action=action,
        from_status=old_status,
        to_status=application.status,
        actor_role=x_role,
        actor=x_actor,
        comment=body.comment,
    ))
    db.commit()
    db.refresh(application)
    return application


@app.get(URL + "/{application_id}/history", response_model=list[HistoryOut])
def get_history(application_id: uuid.UUID, db: Session = Depends(get_db)):
    find_application(db, application_id)
    query = (
        select(History)
        .where(History.application_id == application_id)
        .order_by(History.id)
    )
    return db.scalars(query).all()


@app.get("/health", response_model=Health)
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise AppError(503, "db_unavailable", "База данных недоступна") from exc
    return {"status": "ok", "db": "ok"}
