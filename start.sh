#!/bin/sh
# Запуск на хостинге: миграции, начальные товары, веб-сервер.
set -e

# /data - постоянное хранилище Amvera, оно сохраняется между сборками.
export DATABASE_URL="${DATABASE_URL:-sqlite:////data/db.sqlite3}"

python3 manage.py migrate --noinput
python3 manage.py seed_products
python3 manage.py collectstatic --noinput
exec python3 -m gunicorn tplab2.wsgi --bind "0.0.0.0:${PORT:-8000}" --workers 1 --threads 4
