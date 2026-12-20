"""Паттерн «Состояние»: один класс на каждое состояние заявки.

В словаре actions записано, какие действия разрешены из состояния и какой роли.
Для каждого действия есть метод с таким же именем. Метод проверяет условие,
меняет поля заявки и возвращает код нового статуса.
"""

from app.errors import AppError


def condition_failed(text):
    return AppError(422, "condition_failed", text)


class State:
    code = ""
    actions = {}  # действие -> роль

    def available_actions(self, role):
        return [action for action, owner in self.actions.items() if owner == role]

    def perform(self, action, role, application, data):
        if action not in self.actions:
            text = f"Действие '{action}' недопустимо в состоянии '{self.code}'"
            raise AppError(409, "action_not_allowed", text)
        if self.actions[action] != role:
            text = f"Роль '{role}' не может выполнить действие '{action}'"
            raise AppError(403, "forbidden", text)
        method = getattr(self, action)
        return method(application, data)

    # Отмена нужна в нескольких состояниях, поэтому метод общий
    def cancel(self, application, data):
        return "cancelled"


class EditableState(State):
    """Общая часть черновика и доработки: клиент может править и отправлять."""

    actions = {"submit": "client", "cancel": "client"}

    def submit(self, application, data):
        for field in ("company_name", "inn", "currency", "monthly_turnover"):
            value = getattr(data, field)
            if value is not None:
                setattr(application, field, value)
        return "on_review"


class Draft(EditableState):
    code = "draft"


class Revision(EditableState):
    code = "revision"


class OnReview(State):
    code = "on_review"
    actions = {"approve": "manager", "return_for_revision": "manager"}

    def approve(self, application, data):
        if data.documents_complete is not None:
            application.documents_complete = data.documents_complete
        if not application.documents_complete:
            raise condition_failed("Комплект документов неполный (documents_complete)")
        return "checking"

    def return_for_revision(self, application, data):
        if not data.comment:
            raise condition_failed("Укажите в comment, что нужно исправить")
        application.documents_complete = False
        return "revision"


def result_of_checks(application):
    """Слияние параллельных ветвей: статус меняется, когда готовы обе проверки."""
    if application.risk_level is None or application.requisites_ok is None:
        return "checking"
    if application.risk_level == "high" or not application.requisites_ok:
        return "rejected"
    return "signing"


class Checking(State):
    code = "checking"
    actions = {"compliance_check": "compliance", "backoffice_check": "back_office"}

    def compliance_check(self, application, data):
        if application.risk_level is not None:
            raise condition_failed("Проверка комплаенса уже выполнена")
        if data.risk_level is None:
            raise condition_failed("Укажите risk_level: low, medium или high")
        application.risk_level = data.risk_level
        return result_of_checks(application)

    def backoffice_check(self, application, data):
        if application.requisites_ok is not None:
            raise condition_failed("Проверка бэк-офиса уже выполнена")
        if data.requisites_ok is None:
            raise condition_failed("Укажите requisites_ok: true или false")
        application.requisites_ok = data.requisites_ok
        return result_of_checks(application)


class Signing(State):
    code = "signing"
    actions = {"sign": "client", "cancel": "client", "expire": "system"}

    def sign(self, application, data):
        return "opening"

    def expire(self, application, data):
        # Таймер из BPMN (14 дней). Срок не проверяется, так сказано в задании
        return "expired"


class Opening(State):
    code = "opening"
    actions = {"open_account": "back_office"}

    def open_account(self, application, data):
        if data.account_number is None:
            raise condition_failed("Укажите account_number (20 цифр)")
        application.account_number = data.account_number
        return "opened"


# Конечные состояния: действий нет
class Opened(State):
    code = "opened"


class Rejected(State):
    code = "rejected"


class Cancelled(State):
    code = "cancelled"


class Expired(State):
    code = "expired"


STATE_CLASSES = {
    state.code: state
    for state in (
        Draft, OnReview, Revision, Checking, Signing,
        Opening, Opened, Rejected, Cancelled, Expired,
    )
}


def get_state(status):
    """Восстановить объект состояния по значению status из БД."""
    return STATE_CLASSES[status]()
