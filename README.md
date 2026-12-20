# Открытие счетов юрлицам (РГЗ, вариант 8)

![pipeline](https://github.com/ruwer555/RGZ_RPP/actions/workflows/pipeline.yml/badge.svg?branch=main)

Учебное приложение: заявка на открытие счёта проходит путь от черновика до открытого счёта.

Стек: Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL 16, Docker Compose, GitHub Actions.

## Запуск

```bash
cp .env.example .env          # и впишите в .env свой пароль
docker compose up -d --build
```

Проверка: <http://localhost:8000/health>, документация API: <http://localhost:8000/docs>.

```bash
docker compose down           # остановить
docker compose down -v        # остановить и удалить данные
```

## Тесты

```bash
docker run -d --name test-db -e POSTGRES_PASSWORD=test -p 5432:5432 postgres:16-alpine
python -m venv .venv
source .venv/bin/activate     # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
export POSTGRES_PASSWORD=test # Windows PowerShell: $env:POSTGRES_PASSWORD="test"
python -m scripts.create_schema
pytest -v
ruff check
docker rm -f test-db
```

## Пример запросов (bash)

```bash
URL=http://localhost:8000/api/v1/account-applications

curl -X POST $URL -H "X-Role: client" -H "X-Actor: ivanov" -H "Content-Type: application/json" \
  -d '{"company_name":"OOO Romashka","inn":"5401234567","currency":"RUB","monthly_turnover":1000000}'

# ID берём из ответа
curl -X POST $URL/ID/actions/submit -H "X-Role: client" -H "X-Actor: ivanov"

curl -X POST $URL/ID/actions/approve -H "X-Role: manager" -H "X-Actor: petrova" \
  -H "Content-Type: application/json" -d '{"documents_complete": true}'

curl $URL/ID/history
```

В заголовке `X-Actor` пишите имя латиницей: HTTP-заголовки плохо передают кириллицу.

## Документация

- [BPMN-диаграмма](docs/bpmn.png) ([исходник](docs/bpmn.bpmn))
- [Диаграмма состояний](docs/states.png) ([исходник](docs/states.dot))
- [Состояния и таблица переходов](docs/transitions.md)
