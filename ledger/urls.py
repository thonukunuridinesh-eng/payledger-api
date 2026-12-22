from django.urls import path
from .views import RegisterView, MyWalletView, TransferView, TransactionHistoryView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('wallet/', MyWalletView.as_view(), name='my-wallet'),
    path('transfer/', TransferView.as_view(), name='transfer'),
    path('transactions/', TransactionHistoryView.as_view(), name='transactions'),
]
