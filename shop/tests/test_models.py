from datetime import datetime, timedelta

from django.test import TestCase
from django.utils import timezone

from shop.models import OutOfStockError, Product, Purchase


class ProductTestCase(TestCase):
    def setUp(self):
        Product.objects.create(name="book", price="740")
        Product.objects.create(name="pencil", price="50")

    def test_correctness_types(self):
        self.assertIsInstance(Product.objects.get(name="book").name, str)
        self.assertIsInstance(Product.objects.get(name="book").price, int)
        self.assertIsInstance(Product.objects.get(name="pencil").name, str)
        self.assertIsInstance(Product.objects.get(name="pencil").price, int)

    def test_correctness_data(self):
        self.assertEqual(Product.objects.get(name="book").price, 740)
        self.assertEqual(Product.objects.get(name="pencil").price, 50)


class PurchaseTestCase(TestCase):
    def setUp(self):
        self.product_book = Product.objects.create(name="book", price="740")
        Purchase.objects.create(product=self.product_book,
                                person="Ivanov",
                                address="Svetlaya St.")
        self.purchase = Purchase.objects.get(product=self.product_book)

    def test_correctness_types(self):
        self.assertIsInstance(self.purchase.person, str)
        self.assertIsInstance(self.purchase.address, str)
        self.assertIsInstance(self.purchase.date, datetime)

    def test_correctness_data(self):
        self.assertEqual(self.purchase.person, "Ivanov")
        self.assertEqual(self.purchase.address, "Svetlaya St.")
        self.assertAlmostEqual(self.purchase.date, timezone.now(),
                               delta=timedelta(seconds=10))


class PriceRiseTestCase(TestCase):
    def setUp(self):
        self.product = Product.objects.create(name="phone", price=1000,
                                              stock=100)

    def buy(self, quantity=1, person="Ivanov"):
        purchase = Purchase.make(self.product.pk, person, "Lenina St.",
                                 quantity)
        self.product.refresh_from_db()
        return purchase

    def test_stock_and_sold_change(self):
        self.buy(3)
        self.assertEqual(self.product.stock, 97)
        self.assertEqual(self.product.sold, 3)

    def test_price_is_same_after_nine(self):
        self.buy(9)
        self.assertEqual(self.product.price, 1000)
        self.assertEqual(self.product.until_price_rise, 1)

    def test_price_rises_after_ten_by_different_buyers(self):
        for number in range(10):
            purchase = self.buy(person=f"Buyer {number}")
            self.assertEqual(purchase.unit_price, 1000)
        self.assertEqual(self.product.price, 1150)
        self.assertEqual(self.product.until_price_rise, 10)
        self.assertEqual(self.buy().unit_price, 1150)

    def test_price_rises_again_after_twenty(self):
        self.buy(10)
        self.buy(9)
        self.assertEqual(self.product.price, 1150)
        self.buy(1)
        self.assertEqual(self.product.price, 1323)

    def test_one_purchase_crossing_two_steps(self):
        purchase = self.buy(25)
        self.assertEqual(purchase.unit_price, 1000)
        self.assertEqual(purchase.total, 25000)
        self.assertEqual(self.product.price, 1323)

    def test_other_product_keeps_price(self):
        other = Product.objects.create(name="laptop", price=500, stock=10)
        self.buy(10)
        other.refresh_from_db()
        self.assertEqual(other.price, 500)
        self.assertEqual(other.stock, 10)

    def test_price_is_rounded_to_nearest_rouble(self):
        self.assertEqual(Product.raised_price(990), 1139)   # 1138.5
        self.assertEqual(Product.raised_price(1003), 1153)  # 1153.45


class StockTestCase(TestCase):
    def setUp(self):
        self.product = Product.objects.create(name="phone", price=1000,
                                              stock=2)

    def test_buy_all(self):
        Purchase.make(self.product.pk, "Ivanov", "Lenina St.", 2)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertFalse(self.product.in_stock)

    def test_cannot_buy_more_than_stock(self):
        with self.assertRaises(OutOfStockError):
            Purchase.make(self.product.pk, "Ivanov", "Lenina St.", 3)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)
        self.assertEqual(self.product.sold, 0)
        self.assertEqual(Purchase.objects.count(), 0)

    def test_quantity_must_be_positive(self):
        with self.assertRaises(ValueError):
            self.product.sell(0)

    def test_string_representation(self):
        purchase = Purchase.make(self.product.pk, "Ivanov", "Lenina St.")
        self.assertEqual(str(self.product), "phone")
        self.assertEqual(str(purchase), "Ivanov: phone x 1")
