from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from shop.models import Product


class SeedProductsTestCase(TestCase):
    def seed(self):
        out = StringIO()
        call_command('seed_products', stdout=out)
        return out.getvalue()

    def test_fills_empty_database(self):
        self.seed()
        self.assertEqual(Product.objects.count(), 6)

    def test_does_not_reset_existing_products(self):
        self.seed()
        Product.objects.filter(pk=1).update(stock=3)
        self.assertIn('уже есть', self.seed())
        self.assertEqual(Product.objects.get(pk=1).stock, 3)
