from decimal import Decimal
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Wallet, Transaction


class PayLedgerAPITests(APITestCase):
    def setUp(self):
        # Create two users with wallets
        self.alice = User.objects.create_user(username='alice', password='password123')
        self.alice_wallet = Wallet.objects.create(owner=self.alice, balance=Decimal('1000.00'))

        self.bob = User.objects.create_user(username='bob', password='password123')
        self.bob_wallet = Wallet.objects.create(owner=self.bob, balance=Decimal('500.00'))

        # Log in Alice to get JWT token
        login_res = self.client.post('/api/v1/auth/login/', {
            'username': 'alice',
            'password': 'password123',
        })
        self.token = login_res.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

    def test_successful_transfer(self):
        res = self.client.post(
            '/api/v1/transfer/',
            {'receiver_username': 'bob', 'amount': '250.00'},
            format='json',
            HTTP_IDEMPOTENCY_KEY='key-001',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        self.alice_wallet.refresh_from_db()
        self.bob_wallet.refresh_from_db()
        self.assertEqual(self.alice_wallet.balance, Decimal('750.00'))
        self.assertEqual(self.bob_wallet.balance, Decimal('750.00'))
        self.assertEqual(Transaction.objects.count(), 1)

    def test_idempotent_replay_does_not_double_charge(self):
        payload = {'receiver_username': 'bob', 'amount': '200.00'}

        # First call
        res1 = self.client.post(
            '/api/v1/transfer/', payload, format='json', HTTP_IDEMPOTENCY_KEY='key-dup'
        )
        # Duplicate retry with same Idempotency-Key
        res2 = self.client.post(
            '/api/v1/transfer/', payload, format='json', HTTP_IDEMPOTENCY_KEY='key-dup'
        )

        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertIn('Idempotent replay', res2.data['message'])

        self.alice_wallet.refresh_from_db()
        self.bob_wallet.refresh_from_db()
        self.assertEqual(self.alice_wallet.balance, Decimal('800.00'))
        self.assertEqual(self.bob_wallet.balance, Decimal('700.00'))
        self.assertEqual(Transaction.objects.count(), 1)

    def test_insufficient_balance_fails(self):
        res = self.client.post(
            '/api/v1/transfer/',
            {'receiver_username': 'bob', 'amount': '5000.00'},
            format='json',
            HTTP_IDEMPOTENCY_KEY='key-overdraft',
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data['error'], 'Insufficient balance.')
        self.assertEqual(Transaction.objects.count(), 0)

    def test_missing_idempotency_key_fails(self):
        res = self.client.post(
            '/api/v1/transfer/',
            {'receiver_username': 'bob', 'amount': '100.00'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Idempotency-Key', res.data['error'])
