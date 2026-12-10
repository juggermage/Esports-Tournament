# Lab 5 — Build and check

## What was built

Реалізовано `UC4 Record Match Result` від HTTP-запиту до збереження рахунку, переможця й стану `Completed` у SQLite.

| File | What it is | Model it follows |
|---|---|---|
| [`src/api.py`](../../src/api.py) | Локальний HTTP API, симуляція Discord Bot і повторна публікація. | Діаграма послідовності з Lab 3, контейнер API і ADR-001 з Lab 4. |
| [`src/db.py`](../../src/db.py) | Схема SQLite, зовнішні ключі й демодані. | ERD з Lab 2. |
| [`src/matches.py`](../../src/matches.py) | Переходи станів, перевірка й запис результату, відкладені публікації. | Специфікація з Lab 1, діаграма станів і таблиця подій з Lab 3. |
| [`tests/test_matches.py`](../../tests/test_matches.py) | Автоматичні тести переходів, фіксації результату й повторної публікації. | Таблиця «стан × подія» з Lab 3 і гілки 4a, 4b та 6a з Lab 1. |

## How to run it

Потрібен Python **3.11 або новіший**. Команди нижче для Windows у Git Bash. Виконуй їх із кореня репозиторію. У Linux або macOS заміни `py -3` на `python3`.

Запуск API:

```bash
py -3 -B src/api.py
```

Запуск тестів:

```bash
py -3 -B -m unittest discover -s tests -v
```

Під час першого запуску API створює базу `lab5.sqlite3` у папці `.esports-tournament` у домашньому каталозі. Матчі №1 і №2 починаються в стані `In Progress`, а матч №3 — у стані `Scheduled`. Для повторної демонстрації з чистими даними запусти сервер із `--database "$(mktemp -d)/lab5.sqlite3"`. Щоб перевірити збереження після перезапуску, запускай сервер із тим самим шляхом до бази.

У другому терміналі надішли результат для матчу №1 у свіжій базі:

```bash
curl -i -X POST http://127.0.0.1:8000/matches/1/result \
  -H 'Content-Type: application/json' \
  -d '{"firstScore":3,"secondScore":1,"winnerId":1}'
```

Відповідь `200 OK`:

```json
{
  "id": 1,
  "status": "Completed",
  "firstPlayerId": 1,
  "secondPlayerId": 2,
  "firstPlayerNickname": "Nova",
  "secondPlayerNickname": "Pixel",
  "scheduledAt": "2026-12-10T18:00:00+00:00",
  "firstScore": 3,
  "secondScore": 1,
  "winnerId": 1
}
```

Повтори запит до того самого матчу з іншим рахунком:

```bash
curl -i -X POST http://127.0.0.1:8000/matches/1/result \
  -H 'Content-Type: application/json' \
  -d '{"firstScore":1,"secondScore":3,"winnerId":2}'
```

Відповідь `409 Conflict` для гілки `4a`:

```json
{"error":"Результат можна внести лише для матчу, що триває."}
```

Після перезапуску `GET` повертає перший збережений рахунок:

```bash
curl -i http://127.0.0.1:8000/matches/1
```

Для перевірки гілки `6a` зупини сервер і запусти його з `--discord-offline` на тій самій базі. Надішли коректний результат для матчу №2. API поверне `200 OK` і збереже запис у `discord_outbox`. Після запуску без цього прапорця API повторить публікацію, покаже повідомлення симулятора в консолі й заповнить `sent_at`.

## The state machine in the code

У [`src/matches.py`](../../src/matches.py) функція `next_state()` визначає дозволені переходи за таблицею `TRANSITIONS`. Під час запису результату `record_match_result()` також перевіряє умову переходу: рахунок коректний, а переможець є учасником і має вищий рахунок.

```python
TRANSITIONS = {
    ("Scheduled", "startMatch"): "In Progress",
    ("Scheduled", "cancelMatch"): "Cancelled",
    ("In Progress", "recordMatchResult"): "Completed",
}


def next_state(state, event):
    try:
        return TRANSITIONS[(state, event)]
    except KeyError:
        raise NotAllowed(f"Подія {event} недоступна для матчу в стані {state}.") from None
```

## Code against the models

Each row compares one thing in the models with the code. **Convergence** — the code is as designed.
**Divergence** — the code has something the models do not. **Absence** — the models have something the code does not.
Every difference has a decision: fix the code, fix the model, or accept it with a reason.

| # | In the models | In the code | Verdict | Decision |
|---|---|---|---|---|
| 1 | [Lab 1](../1-requirements/README.md), кроки 4–5 і гілка `4b`. | `record_match_result()` у `src/matches.py` перевіряє учасника, рахунок і переможця, а потім зберігає результат. API повертає `422` за некоректного результату. | Convergence | Правила перевірено тестами на неправильні рахунки й переможця. |
| 2 | [Lab 2](../2-structure/README.md), ERD. | `SCHEMA` у `src/db.py` містить шість таблиць із тими самими назвами, зовнішніми ключами й необов’язковими полями результату. `discord_outbox.match_id` унікальний. | Convergence | Зовнішні ключі ввімкнено для кожного підключення. |
| 3 | [Lab 3](../3-behavior/README.md), крок 2 показує учасників і стан. [Lab 2](../2-structure/README.md) описує `Player.nickname` і `Match.scheduledAt`. | `load_match()` у `src/matches.py` читає ідентифікатори, нікнейми, час і стан матчу. | Divergence (виправлено) | **Fix the code.** Перша версія повертала лише ідентифікатори учасників. До відповіді `GET` додано нікнейми та `scheduledAt`. |
| 4 | [Lab 3](../3-behavior/README.md), діаграма станів і таблиця подій. | У `TRANSITIONS` є три переходи між збереженими станами. `test_state_event_table` перевіряє всі 12 комбінацій. | Convergence | Дозволені та відхилені переходи перевіряються одним набором тестів. |
| 5 | [Lab 3](../3-behavior/README.md), створення матчу й події `startMatch` та `cancelMatch`. | Початкові матчі створює `initialize()` у `src/db.py`. HTTP API приймає запити для перегляду матчу та фіксації результату. | Absence | **Accept.** Демодані дають початковий стан для `Record Match Result`. Переходи запуску й скасування перевіряються в таблиці та тестах. |
| 6 | [Lab 4](../4-architecture/README.md), контейнер `Web App`. | Запити до `src/api.py` надсилаються через `curl`. | Absence | **Accept.** HTTP-клієнта достатньо для перевірки головного сценарію. Реєстрація й перегляд розкладу у вебінтерфейсі лишаються за межами реалізації. |
| 7 | [Lab 4](../4-architecture/README.md), ADR-001 та гілка `6a` з Lab 1. | `record_match_result()` зберігає матч перед викликом бота. Після невдалої публікації `retry_publications()` опрацьовує записи без `sent_at`. | Convergence | Перевірено створення запису після помилки та його обробку після повторного відкриття бази. |
| 8 | [Lab 1](../1-requirements/README.md), передумова входу організатора. | У `src/api.py` запити виконуються від імені демоорганізатора. `load_match()` обмежує доступ його турнірами. | Absence | **Accept.** API слухає лише `127.0.0.1`. Будь-хто з доступом до локального API може внести результат матчу цього демоорганізатора. Для демонстрації достатньо одного демоакаунта. |
| 9 | [Lab 3](../3-behavior/README.md), відповіді `200`, `409` і `422` у діаграмі послідовності. | У `src/api.py` є також `400` для некоректного JSON та `404` для відсутнього матчу. | Divergence | **Accept.** Ці відповіді пояснюють помилки запитів, які виходять за межі основного сценарію та його гілок. |
| 10 | [Lab 4](../4-architecture/README.md), зовнішній `Discord Bot`. ADR-001 передбачає обмежений час очікування відповіді. | `TournamentServer.publish()` виводить повідомлення в консоль або одразу повертає `BotUnavailable` у режимі `--discord-offline`. | Absence | **Accept.** Симуляція дає змогу перевірити гілку `6a` та повторну публікацію. Мережевий виклик і його таймаут залишаються частиною майбутньої інтеграції. |
| 11 | [Lab 2](../2-structure/README.md), назви атрибутів класів і колонок ERD. | `MATCH_FIELDS` у `src/matches.py` читає `first_score`, `second_score` і `scheduled_at` та повертає `firstScore`, `secondScore` і `scheduledAt`. | Convergence | SQL використовує `snake_case`, а JSON використовує імена атрибутів моделі в `camelCase`. |
| 12 | [Lab 1](../1-requirements/README.md), гілка `4a`, та [Lab 3](../3-behavior/README.md), F1. | Стан перевіряється під час запису в `record_match_result()`. Обробник у `src/api.py` повертає `409` із поясненням для організатора. | Divergence (виправлено) | **Fix the code.** Перша версія показувала внутрішню подію `recordMatchResult`. Тепер відповідь пояснює, що результат можна внести лише для матчу, який триває. |
| 13 | [Lab 2](../2-structure/README.md), `BR-2` про переможця. [Lab 1](../1-requirements/README.md), гарантія успіху. | `record_match_result()` перевіряє учасника й вищий рахунок. SQLite однією операцією записує рахунок, переможця та `Completed`. | Convergence | Правило діє в коді сценарію, як передбачає Lab 2. Прямий SQL-запис обходить цю перевірку. Схема сама не вимагає заповненого результату для `Completed`. |

**What the comparison showed.** Після звірки додано нікнейми й час матчу у відповідь API та виправлено пояснення `409` (рядки 3 і 12). Переходи станів і повторну публікацію перевірено тестами. Вебінтерфейс, вхід користувача, мережевий виклик Discord Bot і його таймаут залишаються поза межами цієї реалізації (рядки 6, 8 і 10).
