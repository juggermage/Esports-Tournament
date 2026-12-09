# Lab 2 — Structure and data

## Class diagram (domain model)

```mermaid
classDiagram
    direction LR

    class Player {
        nickname
    }

    class Organizer {
        name
    }

    class Tournament {
        name
        startsAt
    }

    class Registration {
        registeredAt
    }

    class Match {
        scheduledAt
        firstScore
        secondScore
        status : MatchStatus
    }

    class MatchStatus {
        <<enumeration>>
        Scheduled
        In Progress
        Completed
        Cancelled
    }

    Organizer "1" -- "0..*" Tournament : runs
    Player "1" -- "0..*" Registration : submits
    Tournament "1" -- "0..*" Registration : receives
    Tournament "1" -- "0..*" Match : contains
    Match "0..*" -- "1" Player : has first player
    Match "0..*" -- "1" Player : has second player
    Match "0..*" -- "0..1" Player : has winner
    Match ..> MatchStatus
```

How to read it:

- Один `Organizer` може вести від нуля до багатьох турнірів. Кожен `Tournament` має одного організатора.
- Один `Player` може подати від нуля до багатьох реєстрацій. Кожна `Registration` належить одному гравцеві.
- Один `Tournament` може отримати від нуля до багатьох реєстрацій. Кожна `Registration` стосується одного турніру.
- Один `Tournament` може містити від нуля до багатьох матчів. Кожен `Match` належить одному турніру.
- Кожен `Match` має рівно одного першого гравця. Гравець може бути першим учасником у будь-якій кількості матчів.
- Кожен `Match` має рівно одного другого гравця. Гравець може бути другим учасником у будь-якій кількості матчів.
- Кожен `Match` може мати одного переможця. Гравець може бути переможцем у будь-якій кількості матчів.

A rule that the diagram cannot show: За BR-2 переможцем може бути лише один із двох учасників матчу.

## ERD

```mermaid
erDiagram
    organizers ||--o{ tournaments : runs
    players ||--o{ registrations : submits
    tournaments ||--o{ registrations : receives
    tournaments ||--o{ matches : contains
    matches }o--|| players : "has first player"
    matches }o--|| players : "has second player"
    matches }o--o| players : "has winner"
    matches ||--o| discord_outbox : "queues publication"

    organizers {
        integer id PK
        text name
    }

    players {
        integer id PK
        text nickname
    }

    tournaments {
        integer id PK
        integer organizer_id FK
        text name
        timestamp starts_at
    }

    registrations {
        integer id PK
        integer player_id FK
        integer tournament_id FK
        timestamp registered_at
    }

    matches {
        integer id PK
        integer tournament_id FK
        integer first_player_id FK
        integer second_player_id FK
        integer winner_id FK "optional"
        timestamp scheduled_at
        integer first_score "optional before result"
        integer second_score "optional before result"
        text status
    }

    discord_outbox {
        integer id PK
        integer match_id FK, UK
        timestamp created_at
        timestamp sent_at "optional until publication"
    }
```

## From the class diagram to the ERD

| In the class diagram | In the ERD | Rule used |
|---|---|---|
| `Player`, `Organizer`, `Tournament`, `Registration`, `Match` | `players`, `organizers`, `tournaments`, `registrations`, `matches` | Кожен клас стає таблицею з назвою в множині та первинним ключем `id`. |
| `Tournament.startsAt`, `Match.scheduledAt`, `Registration.registeredAt` | `tournaments.starts_at`, `matches.scheduled_at`, `registrations.registered_at` | Атрибут стає колонкою з типом `timestamp` і назвою у `snake_case`. |
| `Organizer` веде турніри | `tournaments.organizer_id` | У зв’язку один-до-багатьох зовнішній ключ розміщують на боці «багато». |
| `Player` подає реєстрації, `Tournament` отримує їх | `registrations.player_id`, `registrations.tournament_id` | Кожна реєстрація посилається на одного гравця й один турнір. |
| `Tournament` містить матчі | `matches.tournament_id` | Зовнішній ключ розміщено в таблиці матчів, на боці «багато». |
| Матч має першого й другого гравців | `matches.first_player_id`, `matches.second_player_id` | Два обов’язкові зв’язки дають два окремі зовнішні ключі до `players`. |
| Матч може мати переможця | `matches.winner_id` | Для необов’язкового зв’язку зовнішній ключ допускає `NULL`. |
| `Match.status : MatchStatus` | `matches.status` | Перелік станів стає текстовою колонкою з фіксованим набором значень. |

**A rule the ERD cannot express — and where it will be enforced:**

За BR-2 переможець має бути одним із двох учасників матчу. Ключ `winner_id` підтверджує, що гравець існує. У сценарії `UC4 Record Match Result` код перед збереженням перевіряє, що переможець збігається з першим або другим учасником і має вищий рахунок, як описано в Lab 1.
