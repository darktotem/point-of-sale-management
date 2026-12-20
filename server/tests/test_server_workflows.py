from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json

import pytest

from app import create_app
from config import TestConfig
from extensions import db
from models import AuditLog, Branch, Organization, Product, Role, User
from utils.dates import local_today
from utils.mpesa_client import MpesaClient


@pytest.fixture
def shop():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        organization = Organization(name="Test Shop")
        db.session.add(organization)
        db.session.flush()
        source = Branch(organization_id=organization.id, name="Source")
        destination = Branch(organization_id=organization.id, name="Destination")
        db.session.add_all([source, destination])
        db.session.flush()

        manager = User(
            organization_id=organization.id,
            name="General Manager",
            username="manager",
            email="manager@example.test",
            role=Role.GENERAL_MANAGER,
        )
        manager.set_password("Password123!")
        cashier = User(
            organization_id=organization.id,
            branch_id=source.id,
            name="Cashier",
            username="cashier",
            email="cashier@example.test",
            role=Role.CASHIER,
        )
        cashier.set_password("Password123!")
        store_manager = User(
            organization_id=organization.id,
            branch_id=source.id,
            name="Store Manager",
            username="store-manager",
            email="store-manager@example.test",
            role=Role.STORE_MANAGER,
        )
        store_manager.set_password("Password123!")
        product = Product(
            organization_id=organization.id,
            name="Milk",
            barcode="milk-1",
            price=Decimal("12.00"),
            cost_price=Decimal("6.00"),
            track_expiry=True,
        )
        db.session.add_all([manager, cashier, store_manager, product])
        db.session.commit()
        ids = {
            "source": source.id,
            "destination": destination.id,
            "product": product.id,
        }

    yield app, ids

    with app.app_context():
        db.session.remove()
        db.drop_all()


def login(client, email):
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.get_json()['token']}"}


def test_client_api_crud_and_server_routes_are_registered(shop):
    app, ids = shop
    client = app.test_client()
    manager_headers = login(client, "manager@example.test")

    assert client.get("/api/branches", headers=manager_headers).status_code == 200
    branch = client.post(
        "/api/branches", headers=manager_headers, json={"name": "Third"}
    )
    assert branch.status_code == 201
    assert client.patch(
        f"/api/branches/{branch.get_json()['id']}",
        headers=manager_headers,
        json={"location": "Town"},
    ).status_code == 200

    staff = client.post(
        "/api/users",
        headers=manager_headers,
        json={
            "name": "New Cashier",
            "email": "new@example.test",
            "password": "Password123!",
            "role": "cashier",
            "branch_id": ids["source"],
        },
    )
    assert staff.status_code == 201
    staff_id = staff.get_json()["id"]
    assert client.patch(
        f"/api/users/{staff_id}", headers=manager_headers, json={"is_active": False}
    ).status_code == 200
    assert client.post(
        f"/api/users/{staff_id}/reset-totp", headers=manager_headers
    ).status_code == 200

    product = client.get(
        f"/api/products/{ids['product']}", headers=manager_headers
    )
    assert product.status_code == 200
    assert product.get_json()["price"] == "12.00"
    assert client.patch(
        f"/api/products/{ids['product']}",
        headers=manager_headers,
        json={"price": "13.00"},
    ).status_code == 200
    assert client.get("/api/stock", headers=manager_headers).status_code == 200
    assert client.get("/api/reports/summary", headers=manager_headers).status_code == 200


def test_customer_credit_limit_and_ledger(shop):
    app, _ = shop
    client = app.test_client()
    manager_headers = login(client, "manager@example.test")
    response = client.post(
        "/api/customers",
        headers=manager_headers,
        json={"name": "Customer", "phone": "555-0100", "credit_limit": "30.00"},
    )
    assert response.status_code == 201
    customer_id = response.get_json()["id"]

    charge = client.post(
        f"/api/customers/{customer_id}/credit-entries",
        headers=manager_headers,
        json={"direction": "charge", "amount": "20.00", "reference": "INV-1"},
    )
    assert charge.status_code == 201
    over_limit = client.post(
        f"/api/customers/{customer_id}/credit-entries",
        headers=manager_headers,
        json={"direction": "charge", "amount": "11.00"},
    )
    assert over_limit.status_code == 409

    payment = client.post(
        f"/api/customers/{customer_id}/credit-entries",
        headers=manager_headers,
        json={"direction": "payment", "amount": "5.00"},
    )
    assert payment.status_code == 201
    customer = client.get(
        f"/api/customers/{customer_id}", headers=manager_headers
    )
    assert customer.get_json()["balance"] == "15.00"
    assert client.get(
        f"/api/customers/{customer_id}/credit-entries", headers=manager_headers
    ).get_json()["total"] == 2


def test_batch_expiry_edit_is_gm_only_audited_and_allows_expired_dates(shop):
    app, ids = shop
    client = app.test_client()
    manager_headers = login(client, "manager@example.test")
    store_manager_headers = login(client, "store-manager@example.test")
    received_expiry = local_today() + timedelta(days=10)

    received = client.post(
        "/api/stock/receive",
        headers=store_manager_headers,
        json={
            "product_id": ids["product"],
            "quantity": 3,
            "expiry_date": received_expiry.isoformat(),
        },
    )
    assert received.status_code == 201
    batch_id = received.get_json()["id"]
    endpoint = f"/api/stock/batches/{batch_id}/expiry-date"
    corrected_expiry = local_today() - timedelta(days=1)

    forbidden = client.patch(
        endpoint,
        headers=store_manager_headers,
        json={"expiry_date": corrected_expiry.isoformat()},
    )
    assert forbidden.status_code == 403

    updated = client.patch(
        endpoint,
        headers=manager_headers,
        json={"expiry_date": corrected_expiry.isoformat()},
    )
    assert updated.status_code == 200
    assert updated.get_json()["expiry_date"] == corrected_expiry.isoformat()
    assert updated.get_json()["tier"] == "red"

    with app.app_context():
        audit = db.session.scalar(
            db.select(AuditLog).where(
                AuditLog.action == "stock_batch_expiry_updated",
                AuditLog.entity_id == batch_id,
            )
        )
        assert audit is not None
        assert audit.before == {"expiry_date": received_expiry.isoformat()}
        assert audit.after == {"expiry_date": corrected_expiry.isoformat()}


def test_count_transfer_shift_sync_and_void_workflows(shop):
    app, ids = shop
    client = app.test_client()
    manager_headers = login(client, "manager@example.test")
    cashier_headers = login(client, "cashier@example.test")

    batch = client.post(
        "/api/stock/receive",
        headers=manager_headers,
        json={
            "product_id": ids["product"],
            "branch_id": ids["source"],
            "quantity": 5,
            "expiry_date": (local_today() + timedelta(days=2)).isoformat(),
            "unit_cost": "6.00",
        },
    )
    assert batch.status_code == 201
    batch_id = batch.get_json()["id"]

    count = client.post(
        "/api/stock-counts",
        headers=manager_headers,
        json={"branch_id": ids["source"]},
    )
    assert count.status_code == 201
    count_id = count.get_json()["id"]
    assert client.patch(
        f"/api/stock-counts/{count_id}/items/{batch_id}",
        headers=manager_headers,
        json={"counted_quantity": 4},
    ).status_code == 200
    assert client.post(
        f"/api/stock-counts/{count_id}/finalize", headers=manager_headers
    ).status_code == 200

    transfer = client.post(
        "/api/transfers",
        headers=manager_headers,
        json={
            "source_branch_id": ids["source"],
            "destination_branch_id": ids["destination"],
            "items": [{"batch_id": batch_id, "quantity": 2}],
        },
    )
    assert transfer.status_code == 201
    transfer_id = transfer.get_json()["id"]
    assert client.post(
        f"/api/transfers/{transfer_id}/dispatch", headers=manager_headers
    ).status_code == 200
    assert client.post(
        f"/api/transfers/{transfer_id}/dispatch", headers=manager_headers
    ).status_code == 409
    assert client.post(
        f"/api/transfers/{transfer_id}/receive", headers=manager_headers
    ).status_code == 200
    assert client.post(
        f"/api/transfers/{transfer_id}/receive", headers=manager_headers
    ).status_code == 409
    stock = client.get(
        f"/api/stock?branch_id={ids['destination']}", headers=manager_headers
    )
    assert stock.get_json()["items"][0]["quantity"] == 2

    shift = client.post(
        "/api/shifts/open",
        headers=cashier_headers,
        json={"opening_cash": "100.00"},
    )
    assert shift.status_code == 201
    sale_input = {
        "client_sale_id": "test-sale-001",
        "items": [{"product_id": ids["product"], "quantity": 1}],
        "payments": [{"method": "cash", "amount": "12.00"}],
    }
    sale = client.post("/api/sales", headers=cashier_headers, json=sale_input)
    assert sale.status_code == 201
    assert client.get(
        "/api/shifts/current", headers=cashier_headers
    ).get_json()["expected_cash"] == "112.00"
    assert client.post(
        f"/api/shifts/{shift.get_json()['id']}/close",
        headers=cashier_headers,
        json={"closing_cash": "111.00"},
    ).get_json()["difference"] == "-1.00"

    opened_at = datetime.fromisoformat(shift.get_json()["opened_at"])
    if opened_at.tzinfo is None:
        opened_at = opened_at.replace(tzinfo=timezone.utc)
    late_offline_sale = {
        "client_sale_id": "test-sale-offline",
        "sold_at": opened_at.isoformat(),
        "items": [{"product_id": ids["product"], "quantity": 1}],
        "payments": [{"method": "cash", "amount": "12.00"}],
    }
    late_sync = client.post(
        "/api/sync/sales",
        headers=cashier_headers,
        json={"sales": [late_offline_sale]},
    )
    assert late_sync.get_json()["items"][0]["status"] == "created"
    closed_shift = client.get(
        "/api/shifts?status=closed", headers=cashier_headers
    ).get_json()["items"][0]
    assert closed_shift["expected_cash"] == "124.00"
    assert closed_shift["difference"] == "-13.00"

    sync = client.post(
        "/api/sync/sales",
        headers=cashier_headers,
        json={"sales": [sale_input, sale_input]},
    )
    assert sync.status_code == 200
    assert [item["status"] for item in sync.get_json()["items"]] == [
        "duplicate",
        "duplicate",
    ]

    void = client.post(
        f"/api/sales/{sale.get_json()['id']}/void-requests",
        headers=cashier_headers,
        json={"reason": "Mistake"},
    )
    assert void.status_code == 201
    assert void.get_json()["requested_by_name"] == "Cashier"
    approved = client.post(
        f"/api/void-requests/{void.get_json()['id']}/approve",
        headers=manager_headers,
    )
    assert approved.status_code == 200
    assert client.get("/api/alerts/expiry", headers=manager_headers).status_code == 200


def test_stock_count_rejects_changes_after_snapshot(shop):
    app, ids = shop
    client = app.test_client()
    manager_headers = login(client, "manager@example.test")
    batch = client.post(
        "/api/stock/receive",
        headers=manager_headers,
        json={
            "product_id": ids["product"],
            "branch_id": ids["source"],
            "quantity": 5,
            "expiry_date": (local_today() + timedelta(days=2)).isoformat(),
        },
    )
    count = client.post(
        "/api/stock-counts",
        headers=manager_headers,
        json={"branch_id": ids["source"]},
    )
    count_id = count.get_json()["id"]
    batch_id = batch.get_json()["id"]
    client.patch(
        f"/api/stock-counts/{count_id}/items/{batch_id}",
        headers=manager_headers,
        json={"counted_quantity": 4},
    )
    write_off = client.post(
        "/api/stock/write-off",
        headers=manager_headers,
        json={"batch_id": batch_id, "quantity": 1, "kind": "damaged", "reason": "test"},
    )
    assert write_off.status_code == 200
    conflict = client.post(
        f"/api/stock-counts/{count_id}/finalize", headers=manager_headers
    )
    assert conflict.status_code == 409


def test_mpesa_client_builds_stk_payload_without_network_calls():
    class FakeMpesaClient(MpesaClient):
        def _open(self, request):
            if "/oauth/" in request.full_url:
                return {"access_token": "test-token"}
            self.payload = json.loads(request.data)
            return {"ResponseCode": "0"}

    client = FakeMpesaClient(
        consumer_key="key",
        consumer_secret="secret",
        shortcode="123456",
        passkey="passkey",
        callback_url="https://example.test/callback",
    )
    response = client.initiate_stk_push(
        "0712345678", Decimal("10"), "POS-1", "Purchase"
    )
    assert response["ResponseCode"] == "0"
    assert client.payload["PhoneNumber"] == "254712345678"
    assert client.payload["Amount"] == 10
