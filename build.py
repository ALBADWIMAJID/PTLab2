"""Сборка на Vercel: тесты, миграции и начальные товары.

Если любой шаг завершился с ошибкой, новая версия не разворачивается,
а сайт продолжает работать на предыдущей.
"""
import os
import subprocess
import sys


def manage(*args, database_url):
    subprocess.run([sys.executable, 'manage.py', *args], check=True,
                   env={**os.environ, 'DATABASE_URL': database_url})


def main():
    # Для миграций нужно прямое подключение, без пула соединений.
    database_url = (os.environ.get('DATABASE_URL_UNPOOLED')
                    or os.environ.get('DATABASE_URL'))
    if not database_url:
        sys.exit('Не задана DATABASE_URL: подключите к проекту базу Neon '
                 '(вкладка Storage) и повторите сборку.')

    # Тесты выполняются во временной базе и не трогают данные магазина.
    manage('test', database_url='sqlite://:memory:')
    manage('migrate', '--noinput', database_url=database_url)
    manage('seed_products', database_url=database_url)


if __name__ == '__main__':
    main()
