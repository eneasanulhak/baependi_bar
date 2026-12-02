"""Gunicorn em um processo com threads (research.md R6).

Um só worker mantém único o contador em memória do limite de login; 8 threads atendem de sobra
os dois celulares do bar.
"""

import os

bind = os.getenv("GUNICORN_BIND", "127.0.0.1:8020")
workers = 1
worker_class = "gthread"
threads = 8
timeout = 60
accesslog = "-"
errorlog = "-"
