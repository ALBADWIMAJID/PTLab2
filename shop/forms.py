from django import forms

from .models import Purchase


class PurchaseForm(forms.ModelForm):
    class Meta:
        model = Purchase
        fields = ['person', 'address', 'quantity']
        labels = {
            'person': 'Ваше имя',
            'address': 'Адрес доставки',
            'quantity': 'Количество',
        }

    def __init__(self, *args, product, **kwargs):
        super().__init__(*args, **kwargs)
        self.product = product
        self.fields['quantity'].widget.attrs['max'] = product.stock

    def clean_quantity(self):
        quantity = self.cleaned_data['quantity']
        if quantity > self.product.stock:
            raise forms.ValidationError(
                f'На складе осталось: {self.product.stock} шт.')
        return quantity
