from django.core.management import call_command
from django.core.management.base import BaseCommand

from shop.models import Product


class Command(BaseCommand):
    help = 'Загружает товары из фикстуры, только если таблица пуста'

    def handle(self, *args, **options):
        if Product.objects.exists():
            self.stdout.write('Товары уже есть, загрузка не нужна')
        else:
            call_command('loaddata', 'products.yaml', stdout=self.stdout)
