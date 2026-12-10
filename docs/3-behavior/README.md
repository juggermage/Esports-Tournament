# Lab 3 — Behavior

## Sequence diagram: UC4 Record Match Result

```mermaid
sequenceDiagram
    actor Organizer
    participant Web as Web App
    participant API
    participant DB as Database
    participant Bot as Discord Bot

    Organizer->>Web: Вибирає матч
    Web->>API: GET /matches/{matchId}
    API->>DB: Читає учасників і стан матчу
    DB-->>API: Повертає учасників і стан
    API-->>Web: 200 OK, дані матчу
    Web-->>Organizer: Показує учасників і поточний стан

    Organizer->>Web: Подає фінальний рахунок і переможця
    Web->>API: POST /matches/{matchId}/result
    API->>DB: Читає актуальний стан і учасників
    DB-->>API: Повертає стан і учасників
    API->>API: Перевіряє стан, рахунок і переможця

    alt 4a — матч не у стані In Progress
        API-->>Web: 409 Conflict, результат можна внести лише для матчу, що триває
        Web-->>Organizer: Показує причину відмови
    else 4b — рахунок або переможець некоректні
        API-->>Web: 422 Unprocessable Content, причина помилки
        Web-->>Organizer: Пояснює, що виправити, і дозволяє подати результат повторно
    else Стан і результат пройшли перевірку
        API->>DB: Записує результат і стан Completed, якщо матч ще у стані In Progress
        DB-->>API: Повертає збережений результат або повідомляє про зміну стану
        alt 4a — стан змінився до запису
            API-->>Web: 409 Conflict, матч уже не триває
            Web-->>Organizer: Показує причину відмови
        else Результат збережено
            API->>Bot: Передає рахунок і переможця для публікації
            alt Бот опублікував результат
                Bot-->>API: Підтверджує публікацію
            else 6a — Discord Bot недоступний
                Note over API,Bot: API отримує помилку або спливає час очікування
                API->>DB: Зберігає запис у discord_outbox для повторної публікації
                DB-->>API: Підтверджує збереження запису
            end
            API-->>Web: 200 OK, рахунок, переможець і стан Completed
            Web-->>Organizer: Показує збережений результат
        end
    end
```

How it follows the use case:

| Use case | In the diagram |
|---|---|
| 1 | `Organizer → Web App`: вибирає матч. |
| 2 | `Web App → API → Database`: отримує дані матчу. `Web App` показує організатору учасників і поточний стан. |
| 3 | `Organizer → Web App → API`: подає рахунок і переможця. |
| 4 | `API` читає актуальні дані, перевіряє стан `In Progress`, два невід’ємні цілі числа в рахунку й те, що переможець є учасником та має вищий рахунок. |
| 5 | `API → Database`: зберігає результат і стан `Completed` однією операцією, яка перевіряє поточний стан матчу. |
| 6 | `API → Discord Bot`: передає рахунок і переможця. Бот підтверджує публікацію. |
| 7 | `API → Web App → Organizer`: показує збережені рахунок, переможця та стан `Completed`. |
| 4a | Якщо матч не триває під час перевірки або вже змінив стан до запису, `API` повертає `409 Conflict`. Сценарій завершується. |
| 4b | Якщо рахунок або переможець некоректні, `API` повертає `422 Unprocessable Content`. Організатор виправляє дані й повертається до кроку 3. |
| 6a | Якщо бот недоступний, `API` зберігає запис у `discord_outbox`. Сценарій продовжується з кроку 7. |

## State machine: Match

```mermaid
stateDiagram-v2
    direction LR
    state "In Progress" as InProgress
    [*] --> Scheduled : scheduleMatch
    Scheduled --> InProgress : startMatch
    Scheduled --> Cancelled : cancelMatch
    InProgress --> Completed : recordMatchResult [рахунок і переможець коректні] / зберегти результат
    Completed --> [*]
    Cancelled --> [*]
```

The states are the values of the enumeration in the [class diagram](../2-structure/README.md).

## State-event table

Every state meets every event. A cell says what happens: **→ State** (a transition), **reject** (the user gets an
error, nothing changes), **ignore** (nothing changes, no error) or **n/a** (the event cannot occur in this state).
No cell stays empty.

| State \ Event | `startMatch` | `cancelMatch` | `recordMatchResult` |
|---|---|---|---|
| **Scheduled** | → `In Progress` | → `Cancelled` | reject |
| **In Progress** | reject | reject | → `Completed`, якщо рахунок і переможець коректні. Інакше reject. |
| **Completed** | reject | reject | reject (F1) |
| **Cancelled** | reject | reject | reject |

## Findings

| # | Cell | What the table showed | Decision |
|---|---|---|---|
| **F1** | `Completed` × `recordMatchResult` | Організатор може повторно надіслати результат зі сторінки, яку відкрив до завершення матчу. Попередня перевірка може пройти в обох запитах, якщо вони надійшли майже одночасно. | Повторний запис відхиляється. У діаграмі послідовності перевірка стану входить до операції запису. Якщо інший запит уже перевів матч у `Completed`, `API` повертає `409 Conflict`. |

## Tests that follow from the model (optional now — you automate at least one in Lab 5)

| Test | Events | Expected | Covers |
|---|---|---|---|
| TC1 | `scheduleMatch` → `startMatch` → `recordMatchResult` із коректним рахунком і переможцем | Матч має стан `Completed`. Рахунок і переможця збережено. | Основний шлях |
| TC2 | Повторний `recordMatchResult` для матчу в стані `Completed` | `409 Conflict`. Збережений рахунок і переможець не змінюються. | Клітинка `Completed` × `recordMatchResult` (F1) |
