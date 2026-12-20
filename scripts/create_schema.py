"""Создаёт таблицы БД. Запуск: python -m scripts.create_schema"""

from app.database import engine
from app.models import Base

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    print("Таблицы созданы")
