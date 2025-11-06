from django.urls import path
from . import views

app_name = 'transaction'

urlpatterns = [
    # Cart & Checkout
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:pk>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:pk>/', views.update_cart, name='update_cart'),
    path('cart/remove/<int:pk>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    
    # Order History & Invoice
    path('history/', views.order_history, name='history'),
    path('invoice/<int:pk>/', views.invoice_view, name='invoice'),
    
    # Debt Management (BARU!)
    path('debt/', views.debt_list, name='debt_list'),
    path('debt/user/<int:user_id>/', views.debt_detail, name='debt_detail'),
    path('debt/my/', views.my_debt, name='my_debt'),
    path('payment/create/<int:order_id>/', views.payment_create, name='payment_create'),
    path('utang/', views.manage_utang, name='manage_utang'),
path('utang/bayar/<int:user_id>/', views.bayar_utang_akumulatif, name='bayar_utang_akumulatif'),


]
