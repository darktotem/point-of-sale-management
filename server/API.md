# Server API additions

All endpoints are under `/api` and require a bearer token unless noted. List
endpoints use `page` and `per_page` and return the shared page shape:
`{ items, page, per_page, total, pages }`. Money is serialized as a decimal
string.

## Customers and credit ledger

- `GET /customers`: search by `search`, optionally include inactive records with
  `active_only=false`.
- `POST /customers`: create `{ name, phone?, email?, credit_limit? }`.
- `GET /customers/<id>` and `PATCH /customers/<id>`: read/update a customer.
- `GET /customers/<id>/credit-entries`: page through the append-only ledger.
- `POST /customers/<id>/credit-entries`: record
  `{ direction: "charge" | "payment", amount, reference?, notes? }`.

General managers and store managers maintain customer profiles and ledger
entries. Cashiers, supervisors, and managers can read them. A `null` credit
limit is unlimited; a payment cannot exceed the current balance, and a charge
cannot cross a configured limit. Entries cannot be edited or deleted.

## Shifts

- `POST /shifts/open`: `{ branch_id?, opening_cash, notes? }`.
- `GET /shifts/current`: return the caller's open shift.
- `POST /shifts/<id>/close`: `{ closing_cash, notes? }`.
- `GET /shifts`: list shifts with optional `branch_id`, `cashier_id`, and
  `status=open|closed` filters.

Cashiers and supervisors can open/close their own shifts; general managers can
also open/close shifts. A cashier may have one open shift at a time. New sales
are linked to the caller's open shift when one exists. Expected cash is opening
cash plus confirmed cash tenders from non-voided sales; the response includes
the counted-cash difference. An offline sale synced later is assigned to the
shift whose open/close interval contains its `sold_at` time, so closed-shift
expected cash and variance reflect those late sales.

## Stock counts

- `POST /stock-counts`: `{ branch_id?, notes? }` creates a count and snapshots
  every existing stock batch at the branch.
- `GET /stock-counts` and `GET /stock-counts/<id>`: list/read counts.
- `PATCH /stock-counts/<id>/items/<batch_id>`:
  `{ counted_quantity }`.
- `POST /stock-counts/<id>/finalize`: reconcile all counted batches.
- `POST /stock-counts/<id>/cancel`: cancel an in-progress count.

Every snapshotted batch must be counted. Finalization is rejected if stock
movements occurred after the snapshot; cancel and start a fresh count instead.
Adjustments are recorded as stock movements and are not silent edits.

## Inter-branch transfers

- `POST /transfers`: `{ source_branch_id, destination_branch_id, items:
  [{ batch_id, quantity }], notes? }`.
- `GET /transfers`, `GET /transfers/<id>`: list/read transfers.
- `POST /transfers/<id>/dispatch`: deduct source batches and mark dispatched.
- `POST /transfers/<id>/receive`: create destination batches, preserving cost
  and expiry, then mark received.
- `POST /transfers/<id>/cancel`: cancel before dispatch.

Transfers move complete line quantities; partial receipts are not supported.
Store managers can operate on transfers involving their assigned branch;
general managers can operate across their organization.

## Bulk import and offline sync

- `POST /import/products`: `{ items: [product, ...] }`, up to 500 products.
  The import is all-or-nothing, validates each item like product creation, and
  rejects duplicate barcodes within the upload.
- `POST /sync/sales`: `{ sales: [sale, ...] }`, up to 50 sales. Each sale uses
  the normal idempotent sale workflow. The response has one outcome per input
  item (`created`, `duplicate`, or `rejected`); successful sales commit
  independently so one invalid offline sale does not discard other valid ones.

## Alerts, branches, and voids

- `GET /alerts/expiry` is an alias for the paginated expiry alert report.
- Branch CRUD remains available at `GET/POST /branches` and
  `PATCH /branches/<id>` (general manager only).
- Void request, approval, rejection, and approver endpoints retain their
  existing `/sales/...`, `/void-requests/...`, and `/approvers` paths.

## M-Pesa client utility

`utils.mpesa_client.MpesaClient` provides a configured Daraja STK-push client,
but the current checkout API still records the cashier-entered M-Pesa
transaction code and does not make provider calls. To use STK push in a future
API flow, configure `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`,
`MPESA_SHORTCODE`, `MPESA_PASSKEY`, `MPESA_CALLBACK_URL`,
`MPESA_ENVIRONMENT` (`sandbox` or `production`), and optionally `MPESA_TIMEOUT`.
