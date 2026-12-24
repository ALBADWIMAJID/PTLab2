from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import ListView
from django.views.generic.edit import CreateView

from .forms import PurchaseForm
from .models import OutOfStockError, Product, Purchase


class ProductList(ListView):
    model = Product
    template_name = 'shop/index.html'
    context_object_name = 'products'


class PurchaseCreate(CreateView):
    model = Purchase
    form_class = PurchaseForm
    template_name = 'shop/purchase_form.html'

    def dispatch(self, request, *args, **kwargs):
        # Товар определяется адресом страницы, а не полем формы.
        self.product = get_object_or_404(Product, pk=kwargs['product_id'])
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), 'product': self.product}

    def get_context_data(self, **kwargs):
        return super().get_context_data(product=self.product, **kwargs)

    def form_valid(self, form):
        try:
            purchase = Purchase.make(self.product.pk, **form.cleaned_data)
        except OutOfStockError as error:
            # Товар раскупили между проверкой формы и покупкой.
            self.product.refresh_from_db()
            form.add_error('quantity', f'На складе осталось: {error} шт.')
            return self.form_invalid(form)
        messages.success(
            self.request,
            f'Спасибо за покупку, {purchase.person}! '
            f'{purchase.product.name}: {purchase.quantity} шт. '
            f'на сумму {purchase.total} руб.')
        return redirect('index')
