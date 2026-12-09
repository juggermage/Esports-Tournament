# Name of Your System

Esports Tournament — система для організації невеликого кіберспортивного турніру з однієї гри. Гравці реєструються на турнір і переглядають розклад матчів, а організатор призначає матчі та фіксує їхні результати. Коли розклад і рахунки публікують лише в Discord-чаті, їх легко пропустити серед інших повідомлень. Система зберігає розклад і результати в одному місці, а Discord Bot публікує підсумок матчу після збереження результату.

| | |
|---|---|
| **Author** | Залєвський Руслан, ІПЗ-32 |
| **Roles** | Player, Organizer |
| **Main use case** | Record Match Result |
| **Entity with a life cycle** | Match — `Scheduled` → `In Progress` → `Completed`. Запланований матч також можна скасувати, тоді він переходить у `Cancelled`. |
| **External system** | Discord Bot — публікує рахунок і переможця в каналі турніру. |

## Labs

| Lab | What is in it | Page |
|---|---|---|
| 1 — Requirements | use case diagram; the specification of one use case | [docs/1-requirements](docs/1-requirements/README.md) |
| 2 — Structure and data | class diagram; ERD; how one maps to the other | [docs/2-structure](docs/2-structure/README.md) |
| 3 — Behavior | one sequence diagram; one state machine with its state-event table | [docs/3-behavior](docs/3-behavior/README.md) |
| 4 — Architecture | C4 model: system context and container views; one decision record | [docs/4-architecture](docs/4-architecture/README.md) |
| 5 — Build and check | the code of the main use case, and the code compared with the models | [docs/5-build](docs/5-build/README.md) |

How AI was used: [docs/ai-log.md](docs/ai-log.md).

## Business rules

The rules of your subject area that the system must keep, whoever uses it. Write two in Lab 1; add a row whenever
you find another one (a guard or a time event of your state machine in Lab 3 is a business rule too).

| # | Rule |
|---|---|
| BR-1 |  Організатор може зафіксувати результат лише для матчу в стані `In Progress`. Після збереження результату матч переходить у стан `Completed`. |
| BR-2 | Переможцем матчу може бути лише один із двох гравців, призначених на цей матч. |
| BR-3 | Організатор може призначити матч лише між двома різними гравцями. |

<!-- Everything marked TODO is yours to replace. When a lab is finished, no TODO is left on its page. -->
