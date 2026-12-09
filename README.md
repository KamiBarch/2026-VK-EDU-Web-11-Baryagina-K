# 2026-VK-EDU-Web-11-Baryagina-K
Домашнее задание по курсу "Веб-технологии"


## Требования

- Python 3.12 или новее (нужен только для локального запуска без Docker; проверено на Django 6.1.2).
- Docker с командой `docker compose`. В Docker запускаются PostgreSQL 17, Redis, Centrifugo, maildev, Celery (воркер и планировщик), Django под gunicorn и nginx. Gunicorn не работает на Windows, основной способ запуска — Docker.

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

Если используете другой подходящий Python, укажите его исполняемый файл при создании `venv`. Виртуальное окружение нужно только для локального запуска Django.

| Переменная | `.env.local` | `.env.docker` |
| --- | --- | --- |
| `SECRET_KEY` | Свой случайный ключ | Тот же ключ |
| `DEBUG` | `True` | `True` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | `localhost,127.0.0.1,web,nginx` |
| `DB_NAME`, `DB_USER` | `best_faq` для обеих переменных | Те же значения |
| `DB_PASSWORD` | Свой пароль базы | Тот же пароль |
| `DB_HOST` | `127.0.0.1` | `db` |
| `DB_PORT` | `5433` | `5432` |
| `REDIS_HOST` | `localhost` | `redis` |
| `EMAIL_HOST` | `localhost` | `maildev` |
| `CENTRIFUGO_API_URL` | `http://localhost:8005/api` | `http://centrifugo:8000/api` |
| `CENTRIFUGO_WS_URL` | `ws://localhost:8005/connection/websocket` | То же значение |
| `CENTRIFUGO_API_KEY`, `CENTRIFUGO_TOKEN_SECRET` | Свои значения (см. ниже) | Те же значения |


### Настройка Centrifugo

| `.env.local` и `.env.docker` | `centrifugo/config.json` |
| --- | --- |
| `CENTRIFUGO_TOKEN_SECRET` | `token_hmac_secret_key` |
| `CENTRIFUGO_API_KEY` | `api_key` |

Случайный секрет можно получить командой `python -c "import secrets; print(secrets.token_hex(32))"`. В `allowed_origins` в `config.json` должны быть адреса, по которым открывается сайт: `http://localhost` (сайт через nginx на порту 80), `http://localhost:8000` и `http://127.0.0.1:8000`. Если сайт открывается по другому адресу, добавьте его туда. Без `http://localhost` real-time ответы на странице, открытой через nginx, не заработают.

## Запуск

Всё запускается в Docker. Локальный `runserver` при этом не запускайте, иначе будет занят порт 8000. Во всех командах `docker compose` нужен `--env-file .env.docker`:

```bash
docker compose --env-file .env.docker up -d --build
docker compose --env-file .env.docker exec web python manage.py migrate
docker compose --env-file .env.docker ps
```

Сайт откроется по адресам:

- <http://localhost/> — через nginx (статика, кеш, проксирование на gunicorn);
- <http://localhost:8000/> — напрямую через gunicorn.

Сервисы:

| Сервис | Для чего | Адрес на компьютере |
| --- | --- | --- |
| `db` | PostgreSQL 17 | `127.0.0.1:5433` |
| `redis` | брокер Celery (БД 0), кеш Django (БД 1), расписание celerybeat (БД 2) | `localhost:6379` |
| `celery` | воркер: письма, публикации в Centrifugo, пересчёт кеша | — |
| `celerybeat` | раз в 5 минут обновляет кеш правой колонки | — |
| `centrifugo` | real-time сообщения о новых ответах; админка Centrifugo | <http://localhost:8005/> |
| `maildev` | локальный SMTP-сервер; письма видны в браузере | <http://localhost:1080/> |
| `web` | Django под gunicorn (два воркера) | <http://localhost:8000/> |
| `wsgi_simple` | простой WSGI-скрипт без Django (ДЗ6) | <http://localhost:8081/?a=1&b=2> |
| `nginx` | статика, `/uploads/`, проксирование и кеш (ДЗ6) | <http://localhost/> |

Логи сервисов: `docker compose --env-file .env.docker logs web` (или `celery`, `nginx`).

Что делать после изменений:

- в Python-коде или шаблонах: `docker compose --env-file .env.docker restart web` (gunicorn, в отличие от `runserver`, сам код не перечитывает);
- в `.env.docker`: `docker compose --env-file .env.docker up -d --force-recreate web` (обычный `restart` переменные заново не читает);
- в `deploy/nginx.conf`: `docker compose --env-file .env.docker restart nginx`. Проверить синтаксис можно командой `docker compose --env-file .env.docker run --rm nginx nginx -t`;
- в `requirements.txt` или `Dockerfile`: `docker compose --env-file .env.docker up -d --build`.

### Локальный запуск Django (альтернатива)

Django можно запустить и локально, без gunicorn и nginx. В активном виртуальном окружении установите зависимости и запустите остальные сервисы:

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

Сайт откроется по адресу <http://127.0.0.1:8000/>. Контейнер `web` в этом режиме не запускайте.

## Тестовые данные

После миграций в новой базе ещё нет вопросов и ответов. Чтобы добавить демоданные, выполните после миграций:

```bash
docker compose --env-file .env.docker exec web python manage.py fill_db 10
```

Если Django запущен локально, в активном `venv`: `python manage.py fill_db 10`.

Команда добавит 100 вопросов и 1 000 ответов. Повторный запуск добавляет новую порцию, а не заменяет существующие записи.


## hw-6

Проект запускается через gunicorn, статику и кеш отдаёт nginx, а производительность связки измерена утилитой `ab`.

| Файл | Для чего |
| --- | --- |
| `deploy/gunicorn.conf.py` | Конфиг gunicorn: приложение `application.wsgi`, два воркера, порт 8000 |
| `deploy/simple_wsgi.py` | Отдельный WSGI-скрипт без Django: выводит список GET и POST параметров, порт 8081 |
| `deploy/nginx.conf` | Конфиг nginx (меньше 50 строк): статика, `/uploads/`, gzip, кеширование в браузере, `upstream`, `proxy_cache` |
| `deploy/results/` | Вывод `ab` для пяти замеров |
| `static/sample.html` | Тестовый статический файл (около 90 КБ, размер подогнан под динамическую страницу) |
| `docker-compose.yml` | Сервисы `web` (gunicorn), `wsgi_simple` и `nginx` |

Также изменены `requirements.txt` (добавлен `gunicorn`), `application/urls.py` (статика приложений под gunicorn) и `MEDIA_URL = '/uploads/'` в `settings.py`.

### Gunicorn

Конфиг `deploy/gunicorn.conf.py`:

```python
wsgi_app = "application.wsgi:application"
bind = "0.0.0.0:8000"
workers = 2
accesslog = "-"
errorlog = "-"
```

В `docker-compose.yml` сервис `web` запускается командой `gunicorn -c deploy/gunicorn.conf.py` (параметр `command`). `CMD` в `Dockerfile` не менялся: чтобы вернуться к `runserver`, уберите строку `command`.

Проверка двух воркеров:

```powershell
docker compose --env-file .env.docker logs web | Select-String "Listening|Booting worker"
docker compose --env-file .env.docker top web
```

В логе должны быть две строки `Booting worker`, а `top` показывает главный процесс gunicorn и два воркера.

### Простой WSGI-скрипт

`deploy/simple_wsgi.py` не использует Django. Он разбирает `QUERY_STRING` (GET) и тело запроса (POST) и выводит параметры списком. Запускается отдельным сервисом `wsgi_simple`:

```bash
gunicorn -b 0.0.0.0:8081 --chdir deploy simple_wsgi:app
```

### Nginx

Какие запросы куда попадают:

| URL | Откуда отдаётся |
| --- | --- |
| `/uploads/...` | Том `media_volume` (`/app/media`) |
| `/static/core/...` | `core/static/core` |
| `/static/debug_toolbar/...` | Проксируется на gunicorn (файлы лежат внутри пакета) |
| `/static/...` | `questions/static` |
| Файлы с расширением `.js .css .jpg .png .html` и т. д. | Каталог `static/` (например, `/sample.html`) |
| Остальные URL (`/`, `/login/`) | Проксируются на gunicorn через `upstream django`, ответы кешируются |


### Tестирование

`ab` запускается из контейнера `httpd:2.4` в сети проекта: так проброс портов Docker Desktop не искажает результаты, а на Windows `ab` отдельно ставить не нужно. Имя сети можно узнать командой `docker network ls` (обычно `<папка проекта>_default`).

Подготовка. Размер `sample.html` должен совпадать с размером динамической страницы (подставьте своё число в `$N`):

```powershell
curl.exe -s -o NUL -w "%{size_download}`n" http://localhost:8000/

$N = 90075
$head = "<!DOCTYPE html><html><head><meta charset='utf-8'><title>sample</title></head><body><!--"
$tail = "--></body></html>"
$fill = "x" * ($N - $head.Length - $tail.Length)
[System.IO.File]::WriteAllText("$PWD\static\sample.html", $head + $fill + $tail)
```

Параметры во всех замерах одинаковы: 2000 запросов, 10 одновременных соединений, без keep-alive:

```powershell
$NET = "<имя сети>"
$REQ = 2000
$CON = 10

function Run-Ab($file, $url, $header) {
    $a = @("run","--rm","--network",$NET,"httpd:2.4","ab","-n","$REQ","-c","$CON")
    if ($header) { $a += @("-H",$header) }
    $a += $url
    docker @a | Out-File -Encoding utf8 "deploy\results\$file"
}

Run-Ab "1_nginx_static.txt"        "http://nginx/sample.html"
Run-Ab "2_gunicorn_static.txt"     "http://web:8000/static/sample.html"
Run-Ab "3_gunicorn_dynamic.txt"    "http://web:8000/"
Run-Ab "4_nginx_proxy_nocache.txt" "http://nginx/" "X-Nocache: 1"

# перед замером 5 прогреть кеш: второй ответ должен быть HIT
curl.exe -s -D - -o NUL http://localhost/
curl.exe -s -D - -o NUL http://localhost/
Run-Ab "5_nginx_proxy_cache.txt"   "http://nginx/"
```

Проверка замеров. Строки `Non-2xx responses` быть не должно:

```powershell
Select-String -Path deploy\results\*.txt -Pattern "Document Length|Requests per second|Failed requests|Non-2xx"
```

Результаты:

| № | Сценарий | Запросов в секунду | Время на запрос, мс | Размер документа, байт |
| --- | --- | --- | --- | --- |
| 1 | Статика напрямую через nginx | 738,56 | 13,540 | 90075 |
| 2 | Статика напрямую через gunicorn | 29,04 | 344,294 | 90075 |
| 3 | Динамика напрямую через gunicorn | 7,13 | 1401,565 | 90060 |
| 4 | Динамика через nginx → gunicorn, без кеша | 6,99 | 1430,869 | 90060 |
| 5 | Динамика через nginx → gunicorn, с `proxy_cache` | 2712,37 | 3,687 | 90063 |

Ответы на вопросы задания:

- **Насколько быстрее отдаётся статика по сравнению с WSGI?** Статика через nginx быстрее динамической страницы через gunicorn в 738,56 / 7,13 ≈ **103,6 раза**. Если сравнивать со статикой, которую отдаёт gunicorn, разница составляет 738,56 / 29,04 ≈ **25,4 раза**.
- **Во сколько раз ускоряет работу `proxy_cache`?** 2712,37 / 6,99 ≈ **388 раз**.

## Адреса

Страницы доступны на <http://localhost/> (через nginx) и на <http://localhost:8000/> (напрямую через gunicorn). При локальном запуске — на <http://127.0.0.1:8000/>.

| Путь | Страница |
| --- | --- |
| `/` | Новые вопросы — **New Questions** |
| `/hot/` | Вопросы по рейтингу — **Hot Questions** |
| `/tag/<slug>/` | Вопросы по тегу; откройте ссылку в секции **Tags** или на карточке вопроса |
| `/question/<id>/` | Вопрос и ответы на него |
| `/search/?q=...` | Результаты поиска по вопросам |
| `/search/suggest/?q=...` | JSON с поисковыми подсказками |
| `/login/` | Вход в существующую учётную запись |
| `/admin/` | Админка Django. Для создания локального суперпользователя: `docker compose --env-file .env.docker exec web python manage.py createsuperuser` (или `python manage.py createsuperuser` при локальном запуске). Через nginx админка открывается без оформления, с оформлением — на `http://localhost:8000/admin/` |
| `/signup/` | Регистрация |
| `/ask/` | Создание вопроса после входа |
| `/profile/` | Настройки профиля после входа |
| `/uploads/...` | Загруженные файлы (аватары) |
| `/static/...` | Статические файлы |


