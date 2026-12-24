from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from shop.models import OutOfStockError, Product, Purchase


class IndexPageTestCase(TestCase):
    def test_webpage_accessibility(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    def test_empty_shop(self):
        self.assertContains(self.client.get('/'), 'Товаров пока нет')

    def test_product_in_stock(self):
        product = Product.objects.create(name='Phone', price=1000, stock=7)
        response = self.client.get('/')
        self.assertContains(response, 'В наличии: 7 шт.')
        self.assertContains(response, reverse('buy', args=[product.pk]))

    def test_sold_out_product_has_no_buy_link(self):
        product = Product.objects.create(name='Phone', price=1000, stock=0)
        response = self.client.get('/')
        self.assertContains(response, 'Нет в наличии')
        self.assertNotContains(response, reverse('buy', args=[product.pk]))


class PurchaseCreateTestCase(TestCase):
    def setUp(self):
        self.product = Product.objects.create(name='Phone', price=1000,
                                              stock=12)
        self.url = reverse('buy', args=[self.product.pk])

    def post(self, quantity=1, **extra):
        data = {'person': 'Иванов', 'address': 'пр. Ленина, 28',
                'quantity': quantity, **extra}
        return self.client.post(self.url, data, follow=True)

    def test_form_page(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'Phone')
        self.assertContains(response, 'max="12"')

    def test_unknown_product(self):
        response = self.client.get(reverse('buy', args=[999]))
        self.assertEqual(response.status_code, 404)

    def test_successful_purchase(self):
        response = self.post(2)
        self.assertRedirects(response, reverse('index'))
        self.assertContains(response, 'Спасибо за покупку, Иванов!')
        self.assertContains(response, 'на сумму 2000 руб.')
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)

    def test_price_on_page_rises_after_ten_units(self):
        for _ in range(9):
            self.assertContains(self.post(), '1000 руб.')
        self.assertContains(self.post(), '1150 руб.')

    def test_quantity_above_stock(self):
        response = self.post(13)
        self.assertContains(response, 'На складе осталось: 12 шт.')
        self.assertEqual(Purchase.objects.count(), 0)

    def test_invalid_quantity(self):
        for quantity in (0, -1, 'abc', ''):
            with self.subTest(quantity=quantity):
                self.assertTrue(self.post(quantity).context['form'].errors)
        self.assertEqual(Purchase.objects.count(), 0)

    def test_required_fields(self):
        errors = self.post(person='', address='').context['form'].errors
        self.assertEqual(set(errors), {'person', 'address'})

    def test_sold_out_page_has_no_form(self):
        Product.objects.update(stock=0)
        response = self.client.get(self.url)
        self.assertContains(response, 'Товар закончился')
        self.assertNotContains(response, '<form')

    def test_stock_ran_out_during_purchase(self):
        with patch.object(Purchase, 'make', side_effect=OutOfStockError(1)):
            response = self.post(2)
        self.assertContains(response, 'На складе осталось: 1 шт.')

    def test_product_in_post_data_is_ignored(self):
        other = Product.objects.create(name='Laptop', price=5, stock=5)
        self.post(product=other.pk)
        self.assertEqual(Purchase.objects.get().product, self.product)


class AdminTestCase(TestCase):
    def setUp(self):
        self.client.force_login(
            User.objects.create_superuser('admin', password='admin'))

    def test_product_list(self):
        Product.objects.create(name='Phone', price=1000, stock=1)
        response = self.client.get(reverse('admin:shop_product_changelist'))
        self.assertContains(response, 'Phone')

    def test_purchases_are_read_only(self):
        product = Product.objects.create(name='Phone', price=1000, stock=1)
        purchase = Purchase.make(product.pk, 'Ivanov', 'Lenina St.')
        response = self.client.get(reverse('admin:shop_purchase_add'))
        self.assertEqual(response.status_code, 403)
        url = reverse('admin:shop_purchase_change', args=[purchase.pk])
        self.assertEqual(self.client.post(url, {}).status_code, 403)
