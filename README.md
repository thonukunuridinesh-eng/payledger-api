# PayLedger API — Idempotent Payment Ledger Engine

A backend payment ledger API built with **Django**, **Django REST Framework (DRF)**, **JWT Authentication**, and **OpenAPI/Swagger documentation**. Designed around data integrity, atomic balance transfers, and safe retry handling via `Idempotency-Key`.

## Key Features
- **JWT Authentication:** Register, obtain access/refresh tokens, and protect wallet & transfer endpoints.
- **Atomic Transfers:** Uses `transaction.atomic()` and row-level locking (`select_for_update()`) so both balance updates succeed together or roll back cleanly.
- **Idempotency Protection:** Enforces a unique `Idempotency-Key` header on `/api/v1/transfer/` to prevent duplicate charges during network retries.
- **Immutable Transaction History:** Records every completed transfer with sender, receiver, amount, timestamp, and idempotency key.
- **Interactive API Docs:** Built-in Swagger UI powered by `drf-spectacular`.

## Tech Stack
- **Language & Framework:** Python, Django, Django REST Framework
- **Auth & Docs:** `djangorestframework-simplejwt`, `drf-spectacular`
- **Database:** SQLite (local dev) — compatible with PostgreSQL

## API Endpoints
| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/register/` | Public | Create user account and wallet |
| `POST` | `/api/v1/auth/login/` | Public | Obtain JWT access & refresh tokens |
| `POST` | `/api/v1/auth/refresh/` | Public | Refresh expired access token |
| `GET` | `/api/v1/wallet/` | Bearer | Retrieve authenticated user's wallet balance |
| `POST` | `/api/v1/transfer/` | Bearer | Transfer funds (requires `Idempotency-Key` header) |
| `GET` | `/api/v1/transactions/` | Bearer | View sent and received transaction history |
| `GET` | `/api/docs/` | Public | Interactive Swagger UI |

## Local Setup
```bash
git clone [https://github.com/thonukunuridinesh-eng/payledger-api.git](https://github.com/thonukunuridinesh-eng/payledger-api.git)
cd payledger-api
python -m venv venv
venv\Scripts\activate   # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
