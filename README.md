# vk-bot

Экосистема асинхронных микросервисов на Python 3.13 / FastAPI для работы с ботами **VK** и **Discord**: обработка сообщений, триггерные ответы, постинг на стену группы, воспроизведение музыки в голосовых каналах, веб-админка и REST API.

## Архитектура

Проект состоит из семи приложений-сервисов, запускаемых через Docker Compose, и инфраструктуры (PostgreSQL, Redis, RabbitMQ, MailHog):

| Сервис | Точка входа | Назначение |
|---|---|---|
| `vk_bot` | `vk_bot.py` | VK-бот: longpoll-обработка сообщений, триггерные ответы, отложенная рассылка, постинг на стену группы, распознавание речи, описания изображений через GigaChat |
| `discord` | `discord_service.py` | Discord-бот: команды, статусы, активности, воспроизведение аудио из YouTube в голосовых каналах (yt-dlp + FFmpeg) |
| `web` | `web.py` | Веб-админка (FastAPI + Jinja2): авторизация, просмотр сообщений VK/Discord, управление триггерами и ответами |
| `rest_api` | `rest_api.py` | REST API: аутентификация, GigaChat, изображения, триггеры-ответы |
| `steam_service` | `steam_service.py` | Интеграция с Steam (python-steam-api) |
| `utils_service` | — | Selenium-сервис для парсинга/скриншотов (отдельный образ с браузером) |
| `db_dumper` | `db_dumper.py` | Плановый дамп БД (cron) с отправкой в VK / SFTP / S3 |

### Инфраструктура

| Компонент | Образ | Ports (host) |
|---|---|---|
| PostgreSQL 15 | `postgres:15` | — (внутренняя сеть) |
| Redis | `redis` | — |
| RabbitMQ | `rabbitmq:3-management` | 5672 (AMQP), 15672 (management UI) |
| MailHog | `mailhog/mailhog` | 8025 (UI), 1025 (SMTP) |
| Nginx | `nginx` | 8080 (раздача статики) |
| CloudBeaver | `dbeaver/cloudbeaver` | 8978 (GUI для БД) |
| Веб-админка | — | **8011** |
| REST API | — | **8010** |

## Технологии

- **Python 3.13**, asyncio
- **FastAPI** + Jinja2 — веб и REST API
- **SQLAlchemy 2.0** + asyncpg + **Alembic** — БД и миграции
- **Redis** — pub/sub, очереди, кэш
- **RabbitMQ** (aio-pika) — обмен сообщениями между сервисами
- **vk-api**, **discord.py**, **yt-dlp**, **FFmpeg** — интеграции
- **GigaChat**, **Google Cloud Speech** — ИИ-функции
- **Docker Compose** — оркестрация

## Структура проекта

```
├── app/
│   ├── business_logic/     # бизнес-логика: VK-постинг, YouTube, рассылки, STT
│   ├── db/                 # слой работы с БД (по доменам)
│   ├── models/             # SQLAlchemy-модели
│   ├── schemas/            # pydantic-схемы
│   ├── services/           # микросервисы (vk_bot, discord, web, rest_api, ...)
│   └── utils/              # инфраструктура: БД, Redis, S3, SFTP, SMTP, asynctask
├── docker/                 # Dockerfiles (base, selenium)
├── etc/                    # конфигурация: local.json, logging.conf, nginx.conf
├── migration/              # Alembic-миграции
├── requirements/           # зависимости (base, selenium, tests)
├── static/                 # статика (css, медиа)
└── templates/              # Jinja2-шаблоны (auth, discord, mail, ...)
```

## Запуск

### Требования

- Docker и Docker Compose
- Токены: VK (group + user), Discord, GigaChat, Steam (опционально)

### Установка

1. Склонируйте репозиторий:

   ```bash
   git clone https://github.com/FaradayMichael/vk-bot.git
   cd vk-bot
   ```

2. Настройте переменные окружения в файле `.env`:

   ```env
   REDIS_PASS=<пароль redis>
   SRVC_CONFIG=etc/local.json
   SRVC_LOG=etc/logging.conf
   PGPASSWORD=postgres
   RABBITMQ_DEFAULT_USER=user
   RABBITMQ_DEFAULT_PASS=pass
   ```

3. Заполните секреты в `etc/local.json` (токены VK, Discord, GigaChat, Steam, ключи S3/SFTP). Файл содержит все настройки сервисов: DSN БД, Redis, SMTP, cron-дамп и т.д.

4. Поднимите все сервисы:

   ```bash
   docker compose up -d --build
   ```

   Миграции (`alembic upgrade head`) выполняются автоматически контейнером `migrations` перед стартом сервисов.

5. Проверьте статус:

   ```bash
   docker compose ps
   ```

### Полезные адреса

- Веб-админка: http://localhost:8011
- REST API: http://localhost:8010
- MailHog (письма): http://localhost:8025
- RabbitMQ Management: http://localhost:15672
- CloudBeaver (БД): http://localhost:8978

## Миграции

Миграции управляются Alembic (`migration/`):

```bash
# применить все миграции (выполняется автоматически при docker compose up)
docker compose run --rm migrations alembic upgrade head

# создать новую миграцию по изменениям моделей
docker compose run --rm migrations alembic revision --autogenerate -m "message"
```

## Разработка

### Зависимости

- `requirements/base.txt` — основные зависимости
- `requirements/selenium.txt` — для образа `utils_service`
- `requirements/tests.txt` — для тестов

Установка в контейнер происходит автоматически при сборке (`docker/base/Dockerfile`).

### Тесты

Проект настроен на **pytest** (`pytest.ini`, `conftest.py`, `requirements/tests.txt`), однако каталог `tests/` в репозитории отсутствует — тесты, судя по всему, ведутся отдельно. После добавления тестов они запускаются так:

```bash
docker compose run --rm web pytest
```

### Стиль кода

- **Black** (line-length 88), конфигурация в `pyproject.toml`
- **Flake8**, конфигурация в `.flake8`

```bash
black app/
flake8 app/
```

## CI/CD

В репозитории настроены два GitHub Actions workflow (каталог `.github/workflows/`):

### CI (`ci.yml`)

Запускается на push в любую ветку и на pull request:

- **Lint** — `flake8` по `app/` и корневым модулям (пока не блокирующий: в коде есть
  унаследованные нарушения, убираем постепенно).
- **Tests** — `pytest`, если в репозитории появится каталог `tests/` (сейчас пропускается).

### Автодеплой (`deploy.yml`)

Запускается при push в `main` (а также вручную через **Actions → Deploy → Run workflow**).

Способ деплоя — **по SSH без docker registry**: runner подключается к серверу и запускает
`git pull` + `docker compose up -d --build` **внутри tmux-сессии** `vk-bot-deploy`.
Образы собираются прямо на сервере, поэтому внешний registry не нужен.

Деплой в tmux нужен для того, чтобы долгая сборка пережила обрыв SSH-соединения, а лог
можно было посмотреть в любой момент:

```bash
ssh <server>
tmux attach -t vk-bot-deploy   # живой просмотр хода деплоя (отключиться: Ctrl+B затем D)
```

После завершения сессия удаляется, её вывод дублируется в `/tmp/vk-bot-deploy.log`
и в лог GitHub Actions. Workflow ждёт завершения и падает, если деплой завершился
с ошибкой (таймаут ожидания — 60 минут).

#### Необходимые secrets

Добавьте в **Settings → Secrets and variables → Actions** репозитория:

| Secret | Описание | Пример |
|---|---|---|
| `DEPLOY_HOST` | Хост/IP сервера | `123.45.67.89` или `example.com` |
| `DEPLOY_USER` | Пользователь SSH | `deploy` |
| `DEPLOY_SSH_KEY` | Приватный SSH-ключ (полное содержимое `id_ed25519`) | `-----BEGIN OPENSSH PRIVATE KEY-----...` |
| `DEPLOY_PATH` | Путь к репозиторию на сервере | `/opt/vk-bot` |
| `DEPLOY_PORT` | *(опционально)* Порт SSH, по умолчанию `22` | `2222` |

#### Требования к серверу

- Установлены `git`, Docker с плагином `docker compose`, а также `tmux` и `bash`
  (деплой выполняется внутри tmux-сессии).
- Пользователь `DEPLOY_USER` имеет доступ к `docker compose` (состоит в группе `docker`).
- Репозиторий по пути `DEPLOY_PATH` склонирован и настроен на remote `origin`.
- На сервере лежит актуальный `.env` (в репозиторий он не попадает).

#### Разовая настройка доступа

```bash
# на сервере: добавить публичный ключ деплой-пользователя в authorized_keys
ssh-copy-id -i ~/.ssh/id_ed25519.pub deploy@<host>

# локально: сгенерировать ключ, если ещё нет (приватная часть идёт в secret DEPLOY_SSH_KEY)
ssh-keygen -t ed25519 -C "github-actions-deploy" -f deploy_key
```

## Лицензия

См. LICENSE (отсутствует — уточните у автора).