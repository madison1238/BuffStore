from app.extensions import db
from app.models import Notification


def create_new_order_notification(order, customer_name):
    """Create a new-order notification if one for this order does not already exist."""
    existing = Notification.query.filter(
        Notification.notification_type == "new_order",
        Notification.message.contains(order.order_number),
    ).first()
    if existing is not None:
        return existing

    notif = Notification(
        notification_type="new_order",
        message=(
            f"New order {order.order_number} placed by {customer_name} "
            f"(${order.total_amount:.2f})."
        ),
    )
    db.session.add(notif)
    return notif


def create_low_stock_notification(product):
    """Create a low-stock notification if no unread alert exists for this product."""
    tag = f"[Product #{product.id}]"
    existing_unread = Notification.query.filter(
        Notification.notification_type == "low_stock",
        Notification.is_read.is_(False),
        Notification.message.contains(tag),
    ).first()
    if existing_unread is not None:
        return existing_unread

    notif = Notification(
        notification_type="low_stock",
        message=(
            f"{tag} Low inventory alert: '{product.name}' has "
            f"{product.inventory_quantity} unit(s) remaining."
        ),
    )
    db.session.add(notif)
    return notif


def list_notifications(limit=20):
    """Return recent notifications ordered newest first."""
    return (
        Notification.query.order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
        .all()
    )


def get_unread_notification_count():
    """Return the number of unread notifications."""
    return Notification.query.filter_by(is_read=False).count()


def mark_notification_read(notification_id):
    """Mark a single notification as read."""
    notif = db.session.get(Notification, notification_id)
    if notif is None:
        return False
    notif.is_read = True
    db.session.commit()
    return True


def mark_all_notifications_read():
    """Mark all unread notifications as read."""
    Notification.query.filter_by(is_read=False).update({"is_read": True})
    db.session.commit()
