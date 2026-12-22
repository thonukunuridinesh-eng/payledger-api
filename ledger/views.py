from drf_spectacular.utils import extend_schema
from django.db import transaction as db_transaction
from django.db.models import Q
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Wallet, Transaction
from .serializers import (
    RegisterSerializer,
    WalletSerializer,
    TransferSerializer,
    TransactionSerializer,
)


class RegisterView(APIView):
    permission_classes = [AllowAny]
  
    @extend_schema(request=RegisterSerializer)
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(
                {
                    "message": "User and wallet created successfully.",
                    "username": user.username,
                    "balance": str(user.wallet.balance),
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MyWalletView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        wallet = request.user.wallet
        return Response(WalletSerializer(wallet).data)


class TransferView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        idempotency_key = request.headers.get('Idempotency-Key')
        if not idempotency_key:
            return Response(
                {"error": "Missing required header: Idempotency-Key"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Return existing transaction if this exact key was already processed
        existing_tx = Transaction.objects.filter(idempotency_key=idempotency_key).first()
        if existing_tx:
            return Response(
                {
                    "message": "Idempotent replay: transfer already processed.",
                    "transaction": TransactionSerializer(existing_tx).data,
                },
                status=status.HTTP_200_OK,
            )

        serializer = TransferSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        receiver_username = serializer.validated_data['receiver_username']
        amount = serializer.validated_data['amount']

        if receiver_username == request.user.username:
            return Response(
                {"error": "Cannot transfer funds to your own wallet."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            receiver_user = User.objects.get(username=receiver_username)
        except User.DoesNotExist:
            return Response(
                {"error": f"Receiver '{receiver_username}' not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Atomic transaction ensures both balance updates succeed or both roll back
        with db_transaction.atomic():
            sender_wallet = Wallet.objects.select_for_update().get(owner=request.user)
            receiver_wallet = Wallet.objects.select_for_update().get(owner=receiver_user)

            if sender_wallet.balance < amount:
                return Response(
                    {"error": "Insufficient balance."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            sender_wallet.balance -= amount
            receiver_wallet.balance += amount
            sender_wallet.save()
            receiver_wallet.save()

            tx = Transaction.objects.create(
                sender=sender_wallet,
                receiver=receiver_wallet,
                amount=amount,
                idempotency_key=idempotency_key,
            )

        return Response(
            {
                "message": "Transfer successful.",
                "transaction": TransactionSerializer(tx).data,
                "new_balance": str(sender_wallet.balance),
            },
            status=status.HTTP_201_CREATED,
        )


class TransactionHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        wallet = request.user.wallet
        txs = Transaction.objects.filter(
            Q(sender=wallet) | Q(receiver=wallet)
        ).order_by('-created_at')
        return Response(TransactionSerializer(txs, many=True).data)
