# Checkpoint — 2026-12-16

Сохранённое состояние проекта hookrelay по итогам сессии. Всё ниже уже на GitHub;
локальные песочницы-тулчейны в /tmp не являются источником правды.

## HEAD коммитов (на момент чекпоинта)

| Репозиторий | HEAD |
|---|---|
| rust | `c66c8e2 docs: Docker smoke пройден — оговорка снята, stub-баг зафиксирован` |
| go | `028a267 docs: Docker smoke пройден — оговорка про несобранный образ снята` |
| python | `504dfea docs: Docker smoke пройден — оговорка про несобранный образ снята` |
| node | `48c22b0 docs: Docker smoke пройден — оговорка про несобранный образ снята` |
| hookrelay (meta, этот файл) | `efb8c65 docs: demo smoke transcript + Demo section (Docker step 2 evidence)` + этот коммит |

## Что работает (доказано в сессии)

- Все 4 реализации: unit + integration тесты зелёные (Rust 7+1, Go/Python/Node 5+1).
- Docker smoke по всем четырём: образы собраны, события доставлены, HMAC валиден
  (транскрипт: `docs/demo/smoke-transcript.txt`).
- GitHub Project «hookrelay» (Kanban): 24 задачи по SDLC-этапам в Done.
- Аудит четырьмя агентами (HR/Techlead/Teamlead/Директор): `docs/AUDIT.md`, правки внесены.

## Известные мелочи

- В Kanban дубль draft `[rust] Worker + binary wiring` (×2) — удалить вручную в UI.
- Корень /DATA в песочнице был недоступен на запись после рестарта сервера;
  проект живёт в `/home/d888/hookrelay`.

## Восстановление окружения (песочница)

Туулчейны ставились в /tmp из-за полного корневого диска (Rust в `/tmp/rustup` +
GCC в `/tmp/sysroot`, Go в `/tmp/go`, Python-пакеты в `/tmp/hookpkgs`, Postgres 17
в `/tmp/pgsysroot` на порту 55432). На нормальной машине достаточно:
Rust ≥1.84, Go ≥1.24, Python ≥3.13 + `pip install -r requirements.txt`,
Node ≥20 + `npm install`, Postgres 16+ — далее команды из README каждой реализации
или `docker compose up --build`.

## Дополнение: Java и PHP

Из параллельного bench-воркспейса (`/DATA/JAVA`, `/DATA/PHP`, HEAD `53622d6` / `5b8d4f3`)
в проект добавлены `java/` (12 коммитов) и `php/` (10 коммитов) — скопированы с сохранением
истории, запушены как `hookrelay-java` и `hookrelay-php`. В теоретический скоринг
COMPARISON не входят (покрывает исходные четыре реализации).
