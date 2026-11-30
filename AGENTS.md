# AGENTS.md

## Project Overview

**The Buff Shop** is a campus bookstore ordering platform that allows customers to browse products, manage a shopping cart, place orders for in-person pickup, and track their order status. Administrators can manage inventory, process orders, manage customer accounts, and view store analytics.

The application is being developed as a multi-page web application using Flask, server-rendered HTML templates, and SQLite.

## 1. Requirements and Documentation

Before implementing or modifying functionality, read and follow these project requirements:

- `FRs.md` — Functional requirements.
- `NFRs.md` — Non-functional requirements.

These files are the primary sources of truth for the application's required functionality and quality expectations.

If an implementation decision conflicts with a documented requirement, prioritize the documented requirement. If requirements conflict with one another, identify the conflict and ask for clarification rather than silently choosing an interpretation.

## 2. Technology Stack

Use the following technologies:

- **Backend:** Python with Flask
- **Frontend:** HTML, CSS, and Jinja2 templates
- **Database:** SQLite
- **ORM:** Flask-SQLAlchemy / SQLAlchemy
- **Authentication:** Flask-Login
- **Forms and CSRF protection:** Flask-WTF
- **Database migrations:** Flask-Migrate
- **Environment variables:** python-dotenv
- **Testing:** pytest and Flask's test client

Do not replace the selected technology stack or introduce a frontend framework such as React or Vue. The application should remain a traditional server-rendered, multi-page Flask application.

Avoid introducing additional dependencies unless they provide a clear benefit. Explain why a new dependency is needed before adding it.

## 3. Project Architecture

Maintain a modular and organized application structure.

- `app/models/` — Database models and relationships.
- `app/routes/` — Flask routes organized by application functionality.
- `app/services/` — Business logic that should be separated from route handlers.
- `app/templates/` — Jinja2 HTML templates.
- `app/static/` — CSS, images, and other static assets.
- `app/extensions.py` — Flask extension initialization.
- `app/__init__.py` — Application factory and application configuration.
- `config.py` — Application configuration.
- `run.py` — Application entry point.
- `instance/` — Local SQLite database and other instance-specific files.
- `tests/` — Automated tests.
- `FRs.md` — Functional requirements.
- `NFRs.md` — Non-functional requirements.

Use Flask Blueprints to organize routes into logical groups, such as authentication, customer functionality, and administrator functionality.

Keep route handlers relatively small. Database operations and more complex business rules should be handled in the appropriate service or model layer.

Do not put the entire application into one Python file.

## 4. Authentication and Authorization

The application must support two user roles:

- **Customer**
- **Admin**

Follow these rules:

- Customers must register and log in before placing orders.
- Passwords must be securely hashed using an appropriate password-hashing method.
- Users must be able to log out securely.
- Disabled accounts must not be allowed to log in or use customer ordering functionality.
- Customers must never be able to access administrator functionality.
- Administrator routes must verify that the authenticated user has the admin role.
- Enforce authorization on the backend, not just by hiding navigation links or buttons.
- Do not provide public administrator registration.
- Provide a secure way to create the initial administrator account without hardcoding credentials into the source code.

Use Flask-Login for session management and Flask-WTF for CSRF protection.

## 5. Database and Data Integrity

Use SQLAlchemy models to represent the application's data and relationships.

The database should support the entities required by the project, including:

- Users
- Products
- Shopping carts and cart items
- Orders and order items
- Notifications, if needed for the required administrator notification functionality

Follow the relationships and functionality described in the requirements.

Important database rules:

- Store monetary values using an appropriate precise representation, such as integer cents or `Decimal`/SQL `Numeric`. Do not use floating-point values for financial calculations.
- Order items must preserve the product name and unit price at the time of purchase. Historical order details must not change when the current product information changes.
- Products referenced by previous orders should be deactivated rather than permanently deleted.
- Inventory quantities must never become negative.
- Use database transactions for operations that must succeed or fail together.
- Avoid duplicate order processing and duplicate inventory restoration.

## 6. Shopping Cart and Checkout

The customer checkout process must follow these rules:

1. The customer must be authenticated.
2. The cart must contain at least one item.
3. Each requested quantity must be valid and available in inventory.
4. Inventory must be checked again when checkout is submitted, not just when an item is added to the cart.
5. The order and its order items must be created successfully.
6. Each order item must store a snapshot of the product name and unit price.
7. Inventory must be decremented by the purchased quantities.
8. A unique order number and pickup verification code must be generated.
9. The order must initially receive the `Placed` status.
10. The customer's cart must be cleared after successful checkout.

The checkout operation must be handled as a database transaction. If any part of checkout fails, all related database changes must be rolled back.

Do not allow customers to purchase quantities exceeding available inventory.

## 7. Order Management and Statuses

Use the following order statuses:

- `Placed`
- `Preparing`
- `Ready for Pick Up`
- `Picked Up`
- `Cancelled`

Enforce valid status transitions:

| Current Status    | Allowed Next Status          |
| ----------------- | ---------------------------- |
| Placed            | Preparing, Cancelled         |
| Preparing         | Ready for Pick Up, Cancelled |
| Ready for Pick Up | Picked Up, Cancelled         |
| Picked Up         | None                         |
| Cancelled         | None                         |

Additional rules:

- Customers may view their own order history and order details.
- Administrators may view and manage all customer orders.
- Only administrators may update order statuses.
- Cancelled and picked-up orders must not be processed as active orders.
- Cancelling an order must restore its inventory quantities when applicable.
- Inventory must only be restored once, even if an order cancellation is submitted more than once.
- Customers pay in person when picking up their orders. Do not implement online payment processing.

## 8. Pickup Verification

Each successfully placed order must receive a unique pickup verification code.

- Only administrators may verify pickup codes.
- A code must correspond to an existing order.
- A successful verification must mark the associated order as `Picked Up`.
- Pickup codes must not be reusable.
- Orders that are already picked up or cancelled must not be processed again.
- Do not expose one customer's pickup code to another customer.

## 9. Inventory Management

Administrators must be able to:

- Add products.
- Update product information.
- Update prices and inventory quantities.
- Deactivate products that are no longer offered.
- View current inventory levels.

Use the following inventory classifications:

| Inventory Quantity | Classification |
| ------------------ | -------------- |
| 5 or more          | In Stock       |
| 1–4                | Low Stock      |
| 0                  | Out of Stock   |

A product with fewer than five units should be included in the low-stock reporting functionality.

## 10. Administrator Dashboard and Analytics

The administrator dashboard must support the analytics described in the project requirements:

- Total revenue.
- Total order count.
- Top five best-selling products by quantity sold.
- Low-stock products with fewer than five units.

The Phase 3 project instructions define total revenue using non-cancelled orders. Use that definition unless the project requirements are clarified otherwise.

The original functional requirements also describe revenue from completed customer pickups. This is a potential requirements conflict, so keep the revenue calculation isolated in the service layer to make its definition easy to change.

Implement administrator notifications for new orders and low-stock inventory if required by the functional requirements.

## 11. Security Requirements

Follow secure development practices throughout the application:

- Never hardcode secret keys, passwords, or other credentials.
- Load sensitive configuration from environment variables.
- Keep `.env` out of version control.
- Maintain `.env.example` with placeholder values.
- Hash passwords before storing them.
- Validate and sanitize user-submitted data.
- Use CSRF protection for forms that modify data.
- Enforce authentication and authorization on protected routes.
- Do not trust values submitted by the browser for prices, order totals, user roles, or inventory quantities.
- Recalculate order totals using trusted database values.
- Return appropriate error messages without exposing sensitive application details.

## 12. Testing and Verification

Write automated tests for important functionality using pytest and Flask's test client.

Prioritize tests for:

- User registration, login, and logout.
- Disabled account restrictions.
- Customer and administrator route permissions.
- Product catalog searching and filtering.
- Shopping cart operations.
- Checkout with sufficient and insufficient inventory.
- Inventory decrement and rollback when checkout fails.
- Order item price snapshots.
- Order status transitions.
- Inventory restoration when cancelling an order.
- Pickup code verification and reuse prevention.
- Administrator inventory management.
- Dashboard analytics and low-stock reporting.

After implementing a feature:

1. Run the relevant tests.
2. Fix any failing tests before moving on.
3. Verify that existing functionality still works.
4. Report what was implemented and which tests were run.

Do not claim a feature is complete unless it has been implemented and verified.

## 13. Development Guidelines

- Implement functionality incrementally rather than generating the entire application at once.
- Follow the functional and non-functional requirements.
- Keep the code readable, modular, and maintainable.
- Use meaningful variable, function, class, and file names.
- Add comments where business logic is not immediately obvious.
- Avoid unnecessary duplication.
- Handle errors gracefully and provide useful user feedback.
- Keep HTML, CSS, route handlers, database models, and business logic appropriately separated.
- Do not introduce placeholder functionality in place of required features.
- Update documentation when implementation decisions or project structure change.

When completing a development phase, summarize:

- What was implemented.
- Which files were created or modified.
- Which requirements were addressed.
- Which tests were performed.
- Any known limitations or remaining work.

**Most importantly:** Treat `FRs.md` and `NFRs.md` as the authoritative project requirements. Build the application to satisfy those requirements while maintaining the architecture, security, and data-integrity rules described in this file.
