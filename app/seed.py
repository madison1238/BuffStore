from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.extensions import db
from app.models import (
    ORDER_STATUS_CANCELLED,
    ORDER_STATUS_PICKED_UP,
    ORDER_STATUS_PLACED,
    ORDER_STATUS_PREPARING,
    ORDER_STATUS_READY,
    ROLE_ADMIN,
    ROLE_CUSTOMER,
    Cart,
    Order,
    OrderItem,
    Product,
    User,
)
from app.services.notification_service import (
    create_low_stock_notification,
    create_new_order_notification,
)

SEED_ADMIN = {
    "name": "Store Administrator",
    "email": "admin@email",
    "password": "admin123",
}

SEED_CUSTOMERS = [
    {
        "name": "Madison Buff",
        "email": "madison.buff@campus.edu",
        "password": "customer123",
    },
    {
        "name": "Ambrosia Buff",
        "email": "ambrosia.buff@campus.edu",
        "password": "customer123",
    },
]

SEED_PRODUCTS = [
    {
        "name": "Introduction to Software Engineering",
        "description": "Core textbook covering requirements, architecture, and testing.",
        "price": Decimal("89.50"),
        "category": "Textbooks",
        "inventory_quantity": 12,
        "is_active": True,
    },
    {
        "name": "Data Structures & Algorithms",
        "description": "Comprehensive reference for trees, graphs, and complexity analysis.",
        "price": Decimal("74.00"),
        "category": "Textbooks",
        "inventory_quantity": 3,
        "is_active": True,
    },
    {
        "name": "CU Buffs Heavyweight Hoodie",
        "description": "Official campus fleece pullover hoodie in black and gold.",
        "price": Decimal("54.99"),
        "category": "Buff Apparel",
        "inventory_quantity": 15,
        "is_active": True,
    },
    {
        "name": "Ralphie Campus Cap",
        "description": "Adjustable cotton twill cap with embroidered Buffs logo.",
        "price": Decimal("24.50"),
        "category": "Buff Apparel",
        "inventory_quantity": 2,
        "is_active": True,
    },
    {
        "name": "Scientific Graphing Calculator",
        "description": "Approved graphing calculator for STEM and engineering courses.",
        "price": Decimal("119.00"),
        "category": "Devices",
        "inventory_quantity": 8,
        "is_active": True,
    },
    {
        "name": "USB-C Multiport Hub",
        "description": "Compact 6-in-1 USB-C adapter with HDMI, USB-A, and SD card reader.",
        "price": Decimal("39.99"),
        "category": "Devices",
        "inventory_quantity": 0,
        "is_active": True,
    },
]


def seed_development_data():
    """Populate development database with repeatable sample users, products, and orders.

    Never overwrites existing records and never deducts current inventory for
    historical orders. Returns a summary dict of created vs. reused items.
    """
    summary = {
        "admin_email": None,
        "admin_created": False,
        "customers_created": 0,
        "products_created": 0,
        "orders_created": 0,
    }

    # 1. Reuse existing admin if one exists, otherwise create dev admin.
    existing_admin = User.query.filter_by(role=ROLE_ADMIN).first()
    if existing_admin is not None:
        summary["admin_email"] = existing_admin.email
    else:
        admin = User(
            name=SEED_ADMIN["name"],
            email=SEED_ADMIN["email"],
            role=ROLE_ADMIN,
            is_active=True,
        )
        admin.set_password(SEED_ADMIN["password"])
        db.session.add(admin)
        summary["admin_email"] = admin.email
        summary["admin_created"] = True

    # 2. Create 2 customer accounts if not already present.
    customers = []
    for cust_data in SEED_CUSTOMERS:
        user = User.query.filter_by(email=cust_data["email"]).first()
        if user is None:
            user = User(
                name=cust_data["name"],
                email=cust_data["email"],
                role=ROLE_CUSTOMER,
                is_active=True,
            )
            user.set_password(cust_data["password"])
            db.session.add(user)
            db.session.flush()
            db.session.add(Cart(user_id=user.id))
            summary["customers_created"] += 1
        elif user.cart is None:
            db.session.add(Cart(user_id=user.id))
        customers.append(user)

    # 3. Create products across Textbooks, Buff Apparel, and Devices.
    products_by_name = {}
    for prod_data in SEED_PRODUCTS:
        product = Product.query.filter_by(name=prod_data["name"]).first()
        if product is None:
            product = Product(**prod_data)
            db.session.add(product)
            db.session.flush()
            summary["products_created"] += 1
        if product.is_active and product.inventory_quantity < 5:
            create_low_stock_notification(product)
        products_by_name[product.name] = product

    # 4. Create 5 historical orders (one per status) without modifying current inventory.
    now = datetime.now(timezone.utc)
    historical_orders = [
        {
            "order_number": "ORD-SEED-1001",
            "pickup_code": "BUFF-SEED01",
            "status": ORDER_STATUS_PLACED,
            "customer": customers[0],
            "created_at": now - timedelta(hours=2),
            "inventory_restored": False,
            "items": [
                ("Introduction to Software Engineering", 1),
                ("Ralphie Campus Cap", 1),
            ],
        },
        {
            "order_number": "ORD-SEED-1002",
            "pickup_code": "BUFF-SEED02",
            "status": ORDER_STATUS_PREPARING,
            "customer": customers[1],
            "created_at": now - timedelta(days=1),
            "inventory_restored": False,
            "items": [
                ("CU Buffs Heavyweight Hoodie", 2),
            ],
        },
        {
            "order_number": "ORD-SEED-1003",
            "pickup_code": "BUFF-SEED03",
            "status": ORDER_STATUS_READY,
            "customer": customers[0],
            "created_at": now - timedelta(days=2),
            "inventory_restored": False,
            "items": [
                ("Scientific Graphing Calculator", 1),
            ],
        },
        {
            "order_number": "ORD-SEED-1004",
            "pickup_code": "BUFF-SEED04",
            "status": ORDER_STATUS_PICKED_UP,
            "customer": customers[1],
            "created_at": now - timedelta(days=5),
            "inventory_restored": False,
            "items": [
                ("Data Structures & Algorithms", 1),
                ("CU Buffs Heavyweight Hoodie", 1),
            ],
        },
        {
            "order_number": "ORD-SEED-1005",
            "pickup_code": "BUFF-SEED05",
            "status": ORDER_STATUS_CANCELLED,
            "customer": customers[0],
            "created_at": now - timedelta(days=7),
            "inventory_restored": True,
            "items": [
                ("USB-C Multiport Hub", 1),
            ],
        },
    ]

    for order_spec in historical_orders:
        existing_order = Order.query.filter_by(
            order_number=order_spec["order_number"]
        ).first()
        if existing_order is not None:
            continue

        total_amount = Decimal("0.00")
        order = Order(
            order_number=order_spec["order_number"],
            user_id=order_spec["customer"].id,
            pickup_code=order_spec["pickup_code"],
            status=order_spec["status"],
            total_amount=Decimal("0.00"),
            inventory_restored=order_spec["inventory_restored"],
            created_at=order_spec["created_at"],
            updated_at=order_spec["created_at"],
        )
        db.session.add(order)

        for prod_name, qty in order_spec["items"]:
            product = products_by_name[prod_name]
            unit_price = Decimal(product.price)
            subtotal = unit_price * qty
            total_amount += subtotal
            db.session.add(
                OrderItem(
                    order=order,
                    product_id=product.id,
                    product_name=product.name,
                    unit_price=unit_price,
                    quantity=qty,
                    subtotal=subtotal,
                )
            )

        order.total_amount = total_amount
        create_new_order_notification(order, order_spec["customer"].name)
        summary["orders_created"] += 1

    db.session.commit()
    return summary
