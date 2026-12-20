# Состояния и переходы заявки на открытие счёта

## Роли

| Код (X-Role) | Роль | Тип |
|---|---|---|
| client | Клиент | внешняя |
| manager | Менеджер | внутренняя |
| compliance | Комплаенс | внутренняя |
| back_office | Бэк-офис | внутренняя |
| system | Система (автоматические шаги) | внутренняя |

## Состояния

| Код | Название | Описание | Вид |
|---|---|---|---|
| draft | Черновик | Клиент создал заявку, но ещё не отправил. | начальное |
| on_review | Проверка менеджером | Менеджер проверяет комплект документов. | |
| revision | На доработке | Заявка возвращена клиенту для исправления. | |
| checking | Параллельные проверки | Комплаенс и бэк-офис одновременно проверяют клиента. | |
| signing | Подписание договора | Банк ждёт от клиента подписанный договор. | |
| opening | Открытие счёта | Договор подписан, бэк-офис открывает счёт. | |
| opened | Счёт открыт | Процесс успешно завершён. | конечное |
| rejected | Отказано | Проверки не пройдены. | конечное |
| cancelled | Отменена | Клиент отказался от заявки. | конечное |
| expired | Закрыта по сроку | Договор не подписан за 14 дней. | конечное |

## Таблица переходов

| № | Текущее состояние | Действие | Роль | Условие перехода | Новое состояние |
|---|---|---|---|---|---|
| 1 | draft | submit | client | — | on_review |
| 2 | draft | cancel | client | — | cancelled |
| 3 | on_review | approve | manager | documents_complete = true | checking |
| 4 | on_review | return_for_revision | manager | comment заполнен | revision |
| 5 | revision | submit | client | — | on_review |
| 6 | revision | cancel | client | — | cancelled |
| 7 | checking | compliance_check | compliance | проверка бэк-офиса не выполнена | checking |
| 8 | checking | compliance_check | compliance | requisites_ok = true и risk_level ≠ high | signing |
| 9 | checking | compliance_check | compliance | проверка бэк-офиса выполнена и (risk_level = high или requisites_ok = false) | rejected |
| 10 | checking | backoffice_check | back_office | проверка комплаенса не выполнена | checking |
| 11 | checking | backoffice_check | back_office | requisites_ok = true и risk_level ≠ high | signing |
| 12 | checking | backoffice_check | back_office | проверка комплаенса выполнена и (risk_level = high или requisites_ok = false) | rejected |
| 13 | signing | sign | client | — | opening |
| 14 | signing | cancel | client | — | cancelled |
| 15 | signing | expire | system | прошло 14 дней (в приложении срок не проверяется) | expired |
| 16 | opening | open_account | back_office | account_number состоит из 20 цифр | opened |

Каждую проверку (compliance_check, backoffice_check) можно выполнить только один раз:
повторный вызов возвращает 422. Результаты ветвей хранятся в полях `risk_level`
и `requisites_ok`.
