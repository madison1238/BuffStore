FR-01 User Registration and Authentication
FR-01-01: The system shall allow new customers to create an account by providing the required registration information, including their name, email address, and password.
FR-01-02: The system shall authenticate registered customers using their email address and password and allow authenticated users to securely log out.
FR-01-03: The system shall prevent disabled customer accounts from logging in or placing orders.

FR-02 Product Catalog and Search
FR-02-01: The system shall display available products in a catalog containing product names, descriptions, prices, categories, and current inventory availability.
FR-02-02: The system shall allow customers to search for products by title or product name.
FR-02-03: The system shall allow customers to filter products by category, such as textbooks, clothing, and lab supplies.
FR-02-04: The system shall display updated product information and inventory availability when customers view the catalog.

FR-03 Shopping Cart Management
FR-03-01: The system shall allow customers to add products, remove products, and modify product quantities in their shopping carts.
FR-03-02: The system shall calculate and display the shopping cart subtotal based on the current prices and quantities of the selected products.

FR-04 Checkout and Order Placement
FR-04-01: The system shall allow authenticated customers to submit an order containing the products and quantities in their shopping carts.
FR-04-02: The system shall verify that sufficient inventory is available for every product before confirming an order.
FR-04–03: The system shall deduct the ordered quantities from inventory when an order is successfully placed and prevent inventory quantities from becoming negative.
FR-04-04: The system shall generate an order confirmation containing a unique order number, order details, total cost, and pickup verification code after a successful checkout.
FR-04-05: The system shall designate all successfully submitted orders with an initial status of Placed.
FR-04-06: The system shall support in-person payment at the bookstore and shall not require online payment processing during checkout.

FR-05 Customer Order Management
FR-05-01: The system shall allow authenticated customers to view a history of their previously placed orders.
FR-05-02: The system shall display the current status of each customer order using the statuses Placed, Preparing, Ready for Pick Up, Picked Up, or Cancelled.
FR-05-03: The system shall allow customers to view the details of an individual order, including its products, quantities, total cost, order number, and pickup verification code.

FR-06 Admin Product and Inventory Management
FR-06-01: The system shall allow authorized administrators to add new products to the bookstore catalog.
FR-06-02: The system shall allow authorized administrators to update existing product information, including product names, descriptions, categories, and prices.
FR-06-03: The system shall allow authorized administrators to remove or deactivate products that are no longer offered for sale.

FR-07 Admin Order Management
FR-07-01: The system shall allow authorized administrators to view all customer orders and their associated details.
FR-07-02: The system shall allow authorized administrators to update order statuses as orders progress through the fulfillment process.
FR-07-03: The system shall restrict order status updates to valid transitions and prevent cancelled or picked-up orders from being processed as active orders.
FR-07-04: The system shall allow authorized administrators to cancel orders and restore the associated product quantities to inventory when applicable.

FR-08 Pickup Verification
FR-08-01: The system shall generate a unique pickup verification code for every successfully placed order.
FR-08-02: The system shall allow authorized administrators to verify a customer's pickup code against the corresponding order.
FR-08-03: The system shall allow an administrator to mark an order as Picked Up only after successful pickup verification.
FR-08-04: The system shall prevent a pickup verification code from being reused to collect an order more than once.

FR-09 User Account Administration
FR-09-01: The system shall allow authorized administrators to view a list of registered customer accounts.
FR-09-02: The system shall allow authorized administrators to enable or disable customer accounts.
FR-09-03: The system shall prevent disabled accounts from accessing customer ordering functionality.

FR-10 Analytics and Notifications
FR-10-01: The system shall display the total revenue generated from completed customer pickups.
FR-10-02: The system shall display the total number of orders placed within the system.
FR-10-03: The system shall identify and display the five best-selling products based on the number of units sold.
FR-10-04: The system shall identify products with fewer than five units remaining and display them in a low-inventory alert list.
FR-10-05: The system shall display an administrative notification when a new customer order is successfully placed.
FR-10-06: The system shall display an administrative notification when a product's inventory falls below five units.

FR-11 Role-Based Application Access
FR-11-01: The system shall provide separate customer and administrator interfaces based on the authenticated user's assigned role.
FR-11-02: The system shall restrict access to administrative functionality and dashboard pages to authorized administrator account
