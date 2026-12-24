from django.contrib import admin

from .models import Product, Purchase


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'stock', 'sold']


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ['date', 'person', 'product', 'quantity', 'unit_price']

    # Покупки оформляются только через магазин, иначе остаток и цена
    # товара разойдутся с историей продаж.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
