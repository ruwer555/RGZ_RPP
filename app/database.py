import os

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

# Пароль берётся из переменной окружения, в коде его нет
url = URL.create(
    "postgresql+psycopg",
    username="postgres",
    password=os.getenv("POSTGRES_PASSWORD"),
    host=os.getenv("POSTGRES_HOST", "localhost"),
    port=5432,
    database="postgres",
)

engine = create_engine(url, connect_args={"connect_timeout": 3})
SessionLocal = sessionmaker(engine)


def get_db():
    """Одна сессия БД на один запрос."""
    with SessionLocal() as db:
        yield db
