# 2026-VK-EDU-Web-11-Baryagina-K
Домашнее задание по курсу "Веб-технологии"


## Требования

- Python 3.12 или новее (локальный запуск проверен на Django 6.1.2).
- Docker с командой `docker compose`. В Docker запускаются PostgreSQL 17, Redis, Centrifugo, maildev, а также Celery (воркер и планировщик). Django — локально.

Выполняйте команды из корня проекта, рядом с `manage.py`.

## Настройка окружения

**Windows PowerShell**

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1

Copy-Item .env.example .env.local
Copy-Item .env.example .env.docker
Copy-Item centrifugo\config.example.json centrifugo\config.json
```

**macOS / Linux**

```bash
python3.12 -m venv venv
source venv/bin/activate
cp .env.example .env.local
cp .env.example .env.docker
cp centrifugo/config.example.json centrifugo/config.json
```

Если используете другой подходящий Python, укажите его исполняемый файл при создании `venv`.

| Переменная | `.env.local` | `.env.docker` |
| --- | --- | --- |
| `SECRET_KEY` | Свой случайный ключ | Тот же ключ |
| `DEBUG` | `True` | `True` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | `localhost,127.0.0.1` |
| `DB_NAME`, `DB_USER` | `best_faq` для обеих переменных | Те же значения |
| `DB_PASSWORD` | Свой пароль базы | Тот же пароль |
| `DB_HOST` | `127.0.0.1` | `db` |
| `DB_PORT` | `5433` | `5432` |
| `REDIS_HOST` | `localhost` | `redis` |
| `EMAIL_HOST` | `localhost` | `maildev` |
| `CENTRIFUGO_API_URL` | `http://localhost:8005/api` | `http://centrifugo:8000/api` |
| `CENTRIFUGO_WS_URL` | `ws://localhost:8005/connection/websocket` | То же значение |
| `CENTRIFUGO_API_KEY`, `CENTRIFUGO_TOKEN_SECRET` | Свои значения (см. ниже) | Те же значения |

Остальные переменные (`REDIS_PORT`, номера БД Redis, `EMAIL_PORT`, `DEFAULT_FROM_EMAIL`, `SITE_URL`, `CENTRIFUGO_NAMESPACE`) оставьте такими, как в `.env.example`.

`5433` — порт компьютера в проверенной конфигурации. Если в `docker-compose.yml` проброшен другой порт, укажите его в `.env.local`. Не добавляйте `.env.local`, `.env.docker` и `centrifugo/config.json` в Git. Если база уже создана, используйте её действующие имя, пользователя и пароль. Если `.env.local` и `.env.docker` уже созданы и настроены, не копируйте файлы заново.

### Настройка Centrifugo

Файл `centrifugo/config.json` не хранится в Git, потому что в нём секреты. Он создаётся копированием `centrifugo/config.example.json` (команда выше), затем в нём нужно заменить значения `CHANGE_ME_...`. Значения секретов должны совпадать в двух местах, иначе браузер не подключится (в логах Centrifugo будет `invalid token`):

| `.env.local` и `.env.docker` | `centrifugo/config.json` |
| --- | --- |
| `CENTRIFUGO_TOKEN_SECRET` | `token_hmac_secret_key` |
| `CENTRIFUGO_API_KEY` | `api_key` |

Случайный секрет можно получить командой `python -c "import secrets; print(secrets.token_hex(32))"`. В `allowed_origins` в `config.json` уже указаны `http://localhost:8000` и `http://127.0.0.1:8000`. Если сайт открывается по другому адресу, добавьте его туда.

## Запуск

В активном виртуальном окружении установите зависимости и запустите сервисы. Во всех командах `docker compose` нужен `--env-file .env.docker`:

```bash
python -m pip install -r requirements.txt
docker compose --env-file .env.docker up -d db redis maildev centrifugo
docker compose --env-file .env.docker ps
```

Когда `db` получит статус `healthy`, выполните:

```bash
python manage.py migrate
docker compose --env-file .env.docker up -d --build celery celerybeat
python manage.py runserver
```

Сайт откроется по адресу <http://127.0.0.1:8000/>.

Сервисы:

| Сервис | Для чего | Адрес на компьютере |
| --- | --- | --- |
| `db` | PostgreSQL 17 | `127.0.0.1:5433` |
| `redis` | брокер Celery (БД 0), кеш Django (БД 1), расписание celerybeat (БД 2) | `localhost:6379` |
| `celery` | воркер: письма, публикации в Centrifugo, пересчёт кеша | — |
| `celerybeat` | раз в 5 минут обновляет кеш правой колонки | — |
| `centrifugo` | real-time сообщения о новых ответах; админка Centrifugo | <http://localhost:8005/> |
| `maildev` | локальный SMTP-сервер; письма видны в браузере | <http://localhost:1080/> |

Логи сервисов: `docker compose --env-file .env.docker logs celery`.

### Запуск всего в Docker (альтернатива)

Django тоже можно запустить в контейнере. В этом случае локальный `runserver` не запускайте, иначе будет занят порт 8000:

```bash
docker compose --env-file .env.docker up -d --build
docker compose --env-file .env.docker exec web python manage.py migrate
```

## Тестовые данные

После миграций в новой базе ещё нет вопросов и ответов. Чтобы добавить демоданные, выполните в активном `venv` после миграций — до запуска сервера или в отдельном терминале:

```bash
python manage.py fill_db 10
```

Если Django запущен в Docker: `docker compose --env-file .env.docker exec web python manage.py fill_db 10`.

Команда добавит 100 вопросов и 1 000 ответов. Повторный запуск добавляет новую порцию, а не заменяет существующие записи.

## Функции ДЗ5

- **Кеш правой колонки.** «Популярные теги» (10 тегов за последние 3 месяца) и «Лучшие пользователи» (за неделю) берутся из Redis. Celery-задачи `refresh_popular_tags` и `refresh_best_members` обновляют кеш каждые 5 минут (расписание в `CELERY_BEAT_SCHEDULE` в `settings.py`). Если кеша нет, данные считаются из БД и кладутся в кеш.
- **Real-time ответы.** После добавления ответа Celery-задача `publish_new_answer` публикует сообщение в канал `questions:question_<id>`. Страница вопроса подключается к Centrifugo с connection-токеном (`/centrifugo/token/`). Если открыта первая страница ответов, новый ответ появляется без перезагрузки, на остальных страницах показывается `alert`.
- **Email.** Задача `notify_question_author` отправляет автору вопроса письмо со ссылкой на вопрос. Письма видны в maildev: <http://localhost:1080/>.
- **Поиск.** Полнотекстовый поиск PostgreSQL (GIN-индекс) по заголовку и тексту вопроса. Подсказки появляются в выпадающем списке под строкой поиска после небольшой паузы в наборе.

## Адреса

| Путь | Страница |
| --- | --- |
| `/` | Новые вопросы — **New Questions** |
| `/hot/` | Вопросы по рейтингу — **Hot Questions** |
| `/tag/<slug>/` | Вопросы по тегу; откройте ссылку в секции **Tags** или на карточке вопроса |
| `/question/<id>/` | Вопрос и ответы на него |
| `/search/?q=...` | Результаты поиска по вопросам |
| `/search/suggest/?q=...` | JSON с поисковыми подсказками |
| `/login/` | Вход в существующую учётную запись |
| `/admin/` | Админка Django. Для создания локального суперпользователя: `python manage.py createsuperuser` |
| `/signup/` | Регистрация |
| `/ask/` | Создание вопроса после входа |
| `/profile/` | Настройки профиля после входа |
