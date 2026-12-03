import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "application.settings")

app = Celery("application")
#  настройки с  CELERY из settings
app.config_from_object("django.conf:settings", namespace="CELERY")
# поиск файлов tasks.py везде
app.autodiscover_tasks()