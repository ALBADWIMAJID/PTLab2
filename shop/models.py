from django.core.validators import MinValueValidator
from django.db import models, transaction


class OutOfStockError(Exception):
    """На складе меньше экземпляров, чем хочет купить покупатель."""


class Product(models.Model):
    # После каждых PRICE_STEP проданных экземпляров товара
    # его цена возрастает на PRICE_RISE_PERCENT процентов.
    PRICE_STEP = 10
    PRICE_RISE_PERCENT = 15

    name = models.CharField('наименование', max_length=200)
    description = models.CharField('описание', max_length=300, blank=True)
    price = models.PositiveIntegerField('цена, руб.')
    stock = models.PositiveIntegerField('остаток на складе', default=0)
    sold = models.PositiveIntegerField('продано', default=0)

    class Meta:
        verbose_name = 'товар'
        verbose_name_plural = 'товары'
        ordering = ['pk']

    def __str__(self):
        return self.name

    @property
    def in_stock(self):
        return self.stock > 0

    @property
    def until_price_rise(self):
        """Сколько экземпляров осталось продать до повышения цены."""
        return self.PRICE_STEP - self.sold % self.PRICE_STEP

    def sell(self, quantity):
        """Списать товар со склада и при необходимости поднять цену.

        Метод только меняет поля объекта, сохраняет их Purchase.make().
        """
        if quantity < 1:
            raise ValueError('Количество должно быть положительным')
        if quantity > self.stock:
            raise OutOfStockError(self.stock)

        rises = ((self.sold + quantity) // self.PRICE_STEP
                 - self.sold // self.PRICE_STEP)
        self.stock -= quantity
        self.sold += quantity
        for _ in range(rises):
            self.price = self.raised_price(self.price)

    @classmethod
    def raised_price(cls, price):
        """Цена после повышения, округлённая до целого рубля."""
        return (price * (100 + cls.PRICE_RISE_PERCENT) + 50) // 100


class Purchase(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE,
                                verbose_name='товар')
    person = models.CharField('имя покупателя', max_length=200)
    address = models.CharField('адрес доставки', max_length=200)
    quantity = models.PositiveIntegerField(
        'количество', default=1, validators=[MinValueValidator(1)])
    unit_price = models.PositiveIntegerField('цена за единицу, руб.',
                                             default=0)
    date = models.DateTimeField('дата', auto_now_add=True)

    class Meta:
        verbose_name = 'покупка'
        verbose_name_plural = 'покупки'
        ordering = ['-date']

    def __str__(self):
        return f'{self.person}: {self.product} x {self.quantity}'

    @property
    def total(self):
        return self.unit_price * self.quantity

    @classmethod
    def make(cls, product_id, person, address, quantity=1):
        """Оформить покупку: списать товар и сохранить запись о ней.

        Строка товара блокируется до конца транзакции, поэтому два
        покупателя не могут одновременно купить последний экземпляр.
        """
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=product_id)
            unit_price = product.price
            product.sell(quantity)
            product.save()
            return cls.objects.create(product=product, person=person,
                                      address=address, quantity=quantity,
                                      unit_price=unit_price)
