from decimal import Decimal
from django.contrib.auth.models import User
from rest_framework import serializers
from .models import Wallet, Transaction


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    initial_balance = serializers.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('1000.00'), write_only=True
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'initial_balance')

    def create(self, validated_data):
        initial_balance = validated_data.pop('initial_balance', Decimal('1000.00'))
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
        )
        Wallet.objects.create(owner=user, balance=initial_balance)
        return user


class WalletSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='owner.username', read_only=True)

    class Meta:
        model = Wallet
        fields = ('id', 'username', 'balance', 'currency', 'created_at')


class TransferSerializer(serializers.Serializer):
    receiver_username = serializers.CharField(max_length=150)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)

    def validate_amount(self, value):
        if value <= Decimal('0.00'):
            raise serializers.ValidationError("Transfer amount must be greater than zero.")
        return value


class TransactionSerializer(serializers.ModelSerializer):
    sender = serializers.CharField(source='sender.owner.username', read_only=True)
    receiver = serializers.CharField(source='receiver.owner.username', read_only=True)

    class Meta:
        model = Transaction
        fields = ('id', 'sender', 'receiver', 'amount', 'idempotency_key', 'status', 'created_at')
