"""Demo data. Run AFTER the tables exist:  flask db upgrade  &&  python seed.py"""
import os
from datetime import timedelta

from app import create_app
from extensions import db
from models import Branch, Category, Organization, Product, Role, User
from services import stock_service
from utils import totp
from utils.dates import local_today


def seed():
    password = os.getenv("SEED_PASSWORD", "ChangeMe123!")

    if db.session.scalar(db.select(Organization.id)):
        print("Database already has data. Nothing seeded.")
        return

    org = Organization(name="Demo Mini-Market")
    db.session.add(org)
    db.session.flush()

    branch1 = Branch(organization_id=org.id, name="Branch 1", location="Town Centre")
    branch2 = Branch(organization_id=org.id, name="Branch 2", location="Westlands")
    db.session.add_all([branch1, branch2])
    db.session.flush()

    def make_user(name, email, role, branch=None, with_totp=False):
        username = email.split('@', 1)[0].replace('-', '_')
        user = User(
            organization_id=org.id, branch_id=branch.id if branch else None,
            name=name, username=username, email=email, role=role,
        )
        user.set_password(password)
        if with_totp:
            user.totp_secret = totp.new_secret()
        db.session.add(user)
        return user

    gm = make_user("General Manager", "gm@demo.test", Role.GENERAL_MANAGER, with_totp=True)
    sup = make_user("Supervisor 1", "supervisor1@demo.test", Role.SUPERVISOR, branch1, with_totp=True)
    stock = make_user("Stock Manager 1", "stock1@demo.test", Role.STORE_MANAGER, branch1)
    make_user("Cashier 1", "cashier1@demo.test", Role.CASHIER, branch1)
    make_user("Cashier 2", "cashier2@demo.test", Role.CASHIER, branch2)
    db.session.flush()

    bakery = Category(organization_id=org.id, name="Bakery")
    dairy = Category(organization_id=org.id, name="Dairy") 
    db.session.add_all([bakery, dairy])
    db.session.flush()
    bread_cat = Category(organization_id=org.id, name="Bread", parent_id=bakery.id)
    db.session.add(bread_cat)
    db.session.flush()

    bread = Product(organization_id=org.id, category_id=bread_cat.id, name="Sliced Bread 400g",
                    barcode="6001000000011", price=65, cost_price=50)
    milk = Product(organization_id=org.id, category_id=dairy.id, name="Fresh Milk 500ml",
                   barcode="6001000000028", price=70, cost_price=55)
    sugar = Product(organization_id=org.id, name="Sugar 1kg", barcode="6001000000035",
                    price=180, cost_price=150, track_expiry=False)
    db.session.add_all([bread, milk, sugar])
    db.session.flush()

    today = local_today()
    stock_service.receive_stock(stock, branch1.id, bread, 20, today + timedelta(days=2), 50)
    stock_service.receive_stock(stock, branch1.id, bread, 30, today + timedelta(days=5), 50)
    stock_service.receive_stock(stock, branch1.id, milk, 24, today + timedelta(days=10), 55)
    stock_service.receive_stock(stock, branch1.id, sugar, 40, None, 150)
    stock_service.receive_stock(gm, branch2.id, bread, 15, today + timedelta(days=4), 50)
    db.session.commit()

    print("Seeded. Log in with any of these (password from SEED_PASSWORD):")
    for u in (gm, sup, stock):
        print(f"  {u.role:16} {u.email}")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        seed()
