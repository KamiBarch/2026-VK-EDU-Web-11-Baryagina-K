wsgi_app = "application.wsgi:application"   
bind = "0.0.0.0:8000"                       # адрес
workers = 2                                 # процесса-воркера 2
accesslog = "-"                             # лог запросов в stdout
errorlog = "-"                              # лог ошибок в stdout