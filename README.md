# POS: multi-branch retail point of sale and inventory

A web app for Kenyan shops with more than one branch. Cashiers take sales (cash and M-Pesa), stock managers receive stock with expiry dates, supervisors approve voids, and the general manager sees every branch in one place.

- **Backend:** Flask, SQLAlchemy, Flask-Migrate, Marshmallow, PyJWT, pyotp (`server/`)
- **Frontend:** React 19, TypeScript, Vite, React Router, TanStack Query, React Compiler (`client/`)
- **Database:** PostgreSQL in production, SQLite for local development

## Contents

1. [Roles](#roles)
2. [What works today](#what-works-today)
3. [Architecture](#architecture)
4. [Database](#database)
5. [Key flows](#key-flows)
6. [Project structure](#project-structure)
7. [Getting started](#getting-started)
8. [API reference](#api-reference)
9. [Design rules worth knowing](#design-rules-worth-knowing)
10. [Not built yet](#not-built-yet)
11. [Repository diagram](#repository-diagram)

## Roles

| Role | Code name | Can do | Branch scope |
|---|---|---|---|
| General manager | `general_manager` | Everything: set prices, view all branches, add staff and branches, approve voids | All branches (can switch or combine) |
| Supervisor | `supervisor` | Approve or reject voids, take sales, view stock, expiry and the dashboard | Own branch |
| Stock manager | `stock_manager` | Receive stock, write off stock, create products (no prices), view stock and expiry | Own branch |
| Cashier | `cashier` | Checkout, view sales, request a void | Own branch |

"Store manager" and "storekeeper" mean the same role as stock manager. Only the general manager can set or change a selling price.

## What works today

- **Checkout:** barcode scan or name search, cart, cash, M-Pesa (transaction code) or split payment, printable receipt.
- **Voids:** a cashier requests, a supervisor approves from their own session, or the cashier enters the supervisor's 6-digit authenticator code at the till. Five wrong codes lock the request.
- **Stock:** receive stock in batches (barcode, quantity, expiry, cost), view levels, batches and movements, write off expired or damaged stock.
- **Expiry tiers:** green, yellow, orange, red (red is expired). The day limits are set per organisation.
- **Dashboard:** net sales, cash and M-Pesa split, voided sales, stock value, expiry counts, stock movement, branch comparison with a combined total.
- **Admin:** staff and branches, authenticator reset.
- **Interface:** light and dark theme, toasts, inline validation, keyboard-friendly, works at phone width.

## Architecture

```mermaid
flowchart LR
  subgraph Browser["Browser (React + TypeScript)"]
    UI["Pages and features"]
    RQ["TanStack Query cache"]
    API["api/ layer (fetch + JWT)"]
    UI --> RQ --> API
  end

  subgraph Server["Flask API (/api)"]
    CT["Controllers (blueprints)"]
    SC["Schemas (Marshmallow validation)"]
    SV["Services (sales, stock, expiry)"]
    UT["Utilities (auth, scope, audit, dates)"]
    CT --> SC
    CT --> SV
    CT --> UT
    SV --> UT
  end

  DB[("PostgreSQL / SQLite")]

  API -- "HTTPS + JSON, Bearer token" --> CT
  SV --> DB
  CT --> DB
```

Each layer has one job:

| Layer | Job |
|---|---|
| Controllers | Read the request, check the role, call a schema and a service, return JSON. No business rules. |
| Schemas | Validate and clean input. Unknown fields are rejected. |
| Services | Business rules and transactions. Only `stock_service.py` writes stock movements. |
| Models | Tables and constraints. |
| Utilities | Auth, role checks, branch scoping, audit log, pagination, time zone helpers. |

## Database

Tables are grouped by purpose. Every table belongs to one organisation; stock, sales and staff also belong to a branch.

```mermaid
erDiagram
  ORGANIZATIONS ||--o{ BRANCHES : has
  ORGANIZATIONS ||--o{ USERS : employs
  ORGANIZATIONS ||--o{ CATEGORIES : owns
  ORGANIZATIONS ||--o{ PRODUCTS : sells
  BRANCHES ||--o{ USERS : "works at"
  CATEGORIES ||--o{ CATEGORIES : "parent of"
  CATEGORIES ||--o{ PRODUCTS : groups
  PRODUCTS ||--o{ STOCK_BATCHES : "received as"
  BRANCHES ||--o{ STOCK_BATCHES : holds
  STOCK_BATCHES ||--o{ STOCK_MOVEMENTS : "changed by"
  BRANCHES ||--o{ SALES : records
  USERS ||--o{ SALES : "rings up"
  SALES ||--|{ SALE_ITEMS : contains
  PRODUCTS ||--o{ SALE_ITEMS : "sold as"
  SALES ||--|{ PAYMENTS : "paid by"
  SALES ||--o{ VOID_REQUESTS : "may have"
  SALES ||--o{ STOCK_MOVEMENTS : causes
  VOID_REQUESTS ||--o{ STOCK_MOVEMENTS : returns
  USERS ||--o{ VOID_REQUESTS : "requests or approves"
  USERS ||--o{ AUDIT_LOGS : performs

  ORGANIZATIONS {
    int id PK
    string name
    json enabled_modules
    int expiry_yellow_days
    int expiry_orange_days
  }
  BRANCHES {
    int id PK
    int organization_id FK
    string name "unique per organisation"
    string location
    bool is_active
    json enabled_modules
  }
  USERS {
    int id PK
    int organization_id FK
    int branch_id FK "null for general manager"
    string name
    string email UK
    string phone
    string password_hash
    string role
    bool is_active
    string totp_secret "authenticator, supervisor and GM"
  }
  CATEGORIES {
    int id PK
    int organization_id FK
    int parent_id FK
    string name
  }
  PRODUCTS {
    int id PK
    int organization_id FK
    int category_id FK
    string name
    string barcode "unique per organisation"
    decimal price "set by general manager only"
    decimal cost_price
    bool track_expiry
    bool is_active
  }
  STOCK_BATCHES {
    int id PK
    int branch_id FK
    int product_id FK
    int quantity "remaining"
    int initial_quantity "received"
    decimal unit_cost
    date expiry_date "null = never expires"
    int received_by_id FK
  }
  STOCK_MOVEMENTS {
    int id PK
    int branch_id FK
    int product_id FK
    int batch_id FK
    string movement_type
    int quantity_change "never zero"
    string reason
    int user_id FK
    int sale_id FK
    int void_request_id FK
    datetime created_at
  }
  SALES {
    int id PK
    string client_sale_id UK "makes retries safe"
    int branch_id FK
    int cashier_id FK
    decimal total
    string status "completed, void_pending, voided"
    datetime sold_at
  }
  SALE_ITEMS {
    int id PK
    int sale_id FK
    int product_id FK
    string product_name "snapshot"
    decimal unit_price "snapshot"
    int quantity
    decimal line_total
  }
  PAYMENTS {
    int id PK
    int sale_id FK
    string method "cash or mpesa"
    decimal amount
    string status
    string mpesa_code UK
    string mpesa_phone
    string checkout_request_id
  }
  VOID_REQUESTS {
    int id PK
    int sale_id FK
    int requested_by_id FK
    int approved_by_id FK
    string reason
    string status "pending, approved, rejected"
    string approval_method "remote or totp"
    int failed_attempts "5 wrong codes lock it"
    datetime resolved_at
  }
  AUDIT_LOGS {
    int id PK
    int organization_id FK
    int branch_id FK
    int user_id FK
    string action
    string entity_type
    int entity_id
    json before
    json after
    datetime created_at
  }
```

### How to read it

- **Stock is a list of batches.** A product received on two dates with two expiry dates is two rows in `stock_batches`. Selling takes from the batch that expires first (FEFO) and skips expired ones.
- **`stock_movements` is the ledger.** Every change to stock (received, sold, void returned, written off, transferred, adjusted) adds a row. The quantity on a batch can always be explained by its movements.
- **Sale items keep a copy** of the product name and price at the time of sale, so editing a product later never changes old receipts.
- **Money** is `Numeric(12,2)` in the database, sent as strings in JSON, and handled as whole cents in the client. No floating point.
- **Times** are stored in UTC. "Today" and expiry tiers use the Africa/Nairobi date.
- **Constraints** the database enforces: positive payment amounts, non-negative prices, non-zero movements, no negative batch quantity, one barcode per organisation, one M-Pesa code per payment.

### Movement types

`received`, `sold`, `void_return`, `write_off_expired`, `write_off_damaged`, `transfer_out`, `transfer_in`, `adjustment`

## Key flows

### Taking a sale

The server ignores any price from the browser. It looks prices up itself and recalculates the total.

```mermaid
sequenceDiagram
  actor C as Cashier
  participant UI as Checkout page
  participant API as POST /api/sales
  participant S as sale_service
  participant DB as Database

  C->>UI: scan items, choose payment
  UI->>API: client_sale_id, items (product, quantity), payments
  API->>S: create_sale
  S->>DB: already seen client_sale_id? return the same sale
  S->>DB: look up prices, check payments add up to the total
  S->>DB: take stock from earliest-expiry batches
  S->>DB: save sale, items, payments, movements, audit row
  S-->>UI: sale with receipt data
  UI-->>C: receipt, toast, stock and reports refresh
```

If the connection drops and the cashier retries, the same `client_sale_id` is sent, so the sale is never recorded twice.

### Voiding a sale

```mermaid
sequenceDiagram
  actor C as Cashier
  actor Sup as Supervisor
  participant API as Void endpoints
  participant DB as Database

  C->>API: request void with a reason
  API->>DB: sale becomes void_pending
  alt Supervisor is elsewhere ("remote")
    Sup->>API: approve from their own session
  else Supervisor is at the till ("totp")
    C->>API: supervisor id + 6-digit authenticator code
    API->>API: wrong code adds 1 attempt, 5 attempts lock the request
  end
  API->>DB: sale becomes voided, items go back to stock (void_return)
  API->>DB: audit row
```

Rules: you cannot approve your own request, and a supervisor must have set up an authenticator (Account page) before code approvals work.

## Project structure

```text
.
├── server/
│   ├── app.py                 app factory, JSON and CORS setup
│   ├── config.py              settings from environment variables
│   ├── extensions.py          db, migrate
│   ├── seed.py                demo organisation, branches, staff, products
│   ├── models/                one file per table
│   ├── schemas/               request validation
│   ├── controllers/           auth, admin, product, stock, sale, report
│   ├── services/              sale_service, stock_service, expiry_service
│   ├── utilities/             security, decorators, scope, audit, dates, totp ...
│   └── tests/                 pytest
└── client/
    ├── vite.config.ts         React Compiler, "@" alias, /api proxy
    └── src/
        ├── api/               one file per backend area, plus the fetch client
        ├── components/
        │   ├── ui/            Button, Input, Modal, Table, Toast, Odometer ...
        │   ├── common/        PageHeader, BranchSwitcher, SortableGrid ...
        │   └── layout/        AppShell, Topbar, PillNav
        ├── features/          auth, checkout, sales, voids, stock, expiry,
        │                      products, reports, admin
        ├── hooks/             shared hooks
        ├── lib/               money, format, roles, navigation, theme
        └── routes/            AppRoutes, paths
```

Frontend rule: a feature never imports another feature. Anything shared moves to `components/`, `hooks/` or `lib/`. The one exception is `features/auth`, which anything may import.

## Getting started

You need Python, Pipenv, and a current Node.js (Vite 8 needs Node 20.19 or newer). Adjust the `cd server` and `pipenv` steps if your Pipfile lives in the repository root.

### 1. Server

```bash
cd server
pipenv install
cp .env.example .env        # then set SECRET_KEY to a long random string
pipenv shell
```

Create the tables and add demo data. For local work you can create tables directly:

```bash
python -c "from app import create_app; from extensions import db; a=create_app(); a.app_context().push(); db.create_all()"
python seed.py
```

For a real database, use migrations instead:

```bash
flask --app app db init       # first time only
flask --app app db migrate -m "initial"
flask --app app db upgrade
python seed.py
```

Run it:

```bash
flask --app app run --port 5000 --debug
```

`SECRET_KEY` is required unless you run with `--debug`.

### 2. Client

```bash
cd client
npm install
npm install qrcode.react
npm install -D @rolldown/plugin-babel @babel/core babel-plugin-react-compiler
cp .env.example .env
npm run dev
```

Open http://localhost:5173. Vite forwards `/api` to Flask on port 5000, so you don't need CORS settings in development. `tsconfig.app.json` must contain `"paths": { "@/*": ["./src/*"] }` under `compilerOptions`.

### Demo accounts

All use the password `ChangeMe123!` (change `SEED_PASSWORD` to use another).

| Role | Email |
|---|---|
| General manager | `gm@demo.test` |
| Supervisor | `supervisor1@demo.test` |
| Stock manager | `stock1@demo.test` |
| Cashier | `cashier1@demo.test` |

Supervisors and the general manager open **Account** and set up an authenticator before they can approve voids with a code.

### Environment variables (server)

| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | Signs login tokens | required outside debug |
| `DATABASE_URL` | Database address | local SQLite file |
| `CORS_ORIGINS` | Allowed browser origins | `http://localhost:5173` |
| `JWT_EXPIRES_HOURS` | Login lifetime | `12` |
| `APP_TIMEZONE` | Shop time zone | `Africa/Nairobi` |
| `TOTP_ISSUER` | Name shown in the authenticator app | `POS` |
| `SEED_PASSWORD` | Password for demo accounts | `ChangeMe123!` |

### Tests and checks

```bash
cd server && pytest
cd client && npx tsc -b && npx oxlint && npm run build
```

### Deploying

- **API (Render):** start command `gunicorn "app:create_app()"`. Set `SECRET_KEY`, `DATABASE_URL` and `CORS_ORIGINS` (your client address). `postgresql://` URLs are converted to the `psycopg` driver automatically.
- **Client:** build with `npm run build` and set `VITE_API_URL` to the API address first.

## API reference

All routes start with `/api` and need `Authorization: Bearer <token>` except login. Lists are paginated (`page`, `per_page`). Non-general-manager users are always limited to their own branch; the general manager can pass `branch_id`.

| Method and path | Who | Purpose |
|---|---|---|
| `POST /auth/login` | anyone | Sign in, returns a token |
| `GET /auth/me` | signed in | Current user |
| `POST /auth/totp/setup` | supervisor, GM | Create an authenticator secret and QR link |
| `GET /categories` | signed in | List categories |
| `POST /categories` | GM, stock manager | Add a category |
| `GET /products`, `GET /products/<id>`, `GET /products/barcode/<code>` | signed in | Find products |
| `POST /products`, `PATCH /products/<id>` | GM, stock manager | Create or edit (only the GM can set prices) |
| `POST /stock/receive` | GM, stock manager | Receive a batch |
| `POST /stock/write-off` | GM, stock manager | Write off expired or damaged stock |
| `GET /stock`, `/stock/batches`, `/stock/movements` | GM, stock, supervisor | Levels, batches, ledger |
| `POST /sales` | cashier, supervisor, GM | Create a sale (idempotent) |
| `GET /sales`, `GET /sales/<id>` | cashier, supervisor, GM | List and view |
| `POST /sales/<id>/void-requests` | cashier, supervisor | Ask for a void |
| `GET /void-requests` | cashier, supervisor, GM | List requests |
| `POST /void-requests/<id>/approve` | supervisor, GM | Approve from own session |
| `POST /void-requests/<id>/approve-totp` | cashier, supervisor, GM | Approve with a supervisor's 6-digit code |
| `POST /void-requests/<id>/reject` | supervisor, GM | Reject |
| `GET /approvers` | cashier, supervisor, GM | Who can approve by code |
| `GET /reports/summary` | supervisor, GM | Dashboard totals |
| `GET /reports/expiry-alerts` | GM, stock manager, supervisor | Batches by expiry tier |
| `GET /reports/branches` | GM | Branch comparison |
| `GET/POST/PATCH /branches` | GM | Branch admin |
| `GET/POST/PATCH /users`, `POST /users/<id>/reset-totp` | GM | Staff admin |

## Design rules worth knowing

- The server never trusts a price, total, role or branch from the browser.
- Services own transactions. Only `stock_service.py` writes `stock_movements`.
- Stock leaves the earliest-expiring batch first; expired batches are never sold.
- A void changes the sale status, returns stock and writes an audit row, all in one transaction.
- Sales are idempotent through `client_sale_id`; M-Pesa codes are unique.
- The interface animates only in response to something the person did: nothing loops, and reduced-motion settings are respected.

## Not built yet

- M-Pesa STK push (the prompt on the customer's phone). For now the cashier types the transaction code.
- Stock counts that compare expected and counted stock, with a loss and mismatch dashboard.
- Transfers between branches (the movement types exist; there is no screen).
- CSV or Excel import from the old POS.
- Offline selling with a queue that syncs later.

## Repository diagram
[![Architecture diagram of darktotem/point-of-sale-management](https://gitdiagram.com/darktotem/point-of-sale-management/diagram.png)](https://gitdiagram.com/darktotem/point-of-sale-management?utm_source=readme&utm_medium=picture)

`https://github.com/<your-username>/<repo>`

to

`https://gitdiagram.com/<your-username>/<repo>`

and paste a screenshot or export under this heading. The architecture diagram above is the hand-written version and renders on GitHub as it is.
