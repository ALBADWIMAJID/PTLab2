from django.urls import path

from . import views

urlpatterns = [
    path('', views.ProductList.as_view(), name='index'),
    path('buy/<int:product_id>/', views.PurchaseCreate.as_view(), name='buy'),
]
