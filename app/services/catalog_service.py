from app.models import Product

CATALOG_CATEGORIES = (
    "Textbooks",
    "Buff Apparel",
    "Devices",
    "Clothing",
    "Lab Supplies",
)


def list_active_products(search_query=None, category=None):
    """Return active products optionally filtered by name search and category."""
    query = Product.query.filter_by(is_active=True)

    if search_query:
        cleaned = search_query.strip()
        if cleaned:
            query = query.filter(Product.name.ilike(f"%{cleaned}%"))

    if category and category in CATALOG_CATEGORIES:
        query = query.filter(Product.category == category)

    return query.order_by(Product.name.asc()).all()


def get_active_product(product_id):
    """Return an active product by ID, or None if missing or inactive."""
    return Product.query.filter_by(id=product_id, is_active=True).first()
