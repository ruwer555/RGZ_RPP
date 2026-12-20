class AppError(Exception):
    """Ошибка приложения: HTTP-код, короткий код ошибки и описание."""

    def __init__(self, status_code: int, error: str, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.error = error
        self.detail = detail
