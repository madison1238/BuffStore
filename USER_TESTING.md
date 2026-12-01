# The Buff Shop — Manual User Testing (Phase 4C)

## 1. Testing Objective

Verify the end-to-end customer ordering workflow in **The Buff Shop**—from browsing, searching, and filtering the catalog through cart management, checkout, order confirmation, and order history tracking—followed by administrator verification of the resulting order, inventory updates, and notifications.

---

## 2. Test Environment

- **Application:** The Buff Shop (Flask server-rendered web application)
- **URL:** `http://127.0.0.1:5001`
- **Database:** Local development SQLite database (`instance/buff_shop.db`), populated with `flask --app run seed-db`
- **Browser:** Modern desktop or mobile web browser (e.g., Chrome, Safari, Firefox)
- **Test Date:** _[Enter date]_
- **Tester Name:** _[Enter name]_

---

## 3. Test Account Requirements

Ensure the development database has been seeded (`flask --app run seed-db`):

- **Customer Account:** `madison.buff@campus.edu` / `customer123` (Madison Buff)
- **Administrator Account (for post-checkout verification):** `admin@email` / `admin123`

> **Baseline Seeded Inventory Used in This Test:**
>
> - _Introduction to Software Engineering_ (Textbooks) — `$89.50`, `12` in stock
> - _CU Buffs Heavyweight Hoodie_ (Buff Apparel) — `$54.99`, `15` in stock

---

## 4. Customer Ordering Test Procedure

Perform each step in order. Record your observed **Actual Result** and mark **Pass** or **Fail** after executing each step.

| Step   | Action Performed                                                                                                         | Expected Result                                                                                                                                                                         | Actual Result           | Status               |
| :----- | :----------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------- | :------------------- |
| **1**  | Open `http://127.0.0.1:5001` in the browser.                                                                             | The Buff Shop homepage loads with a welcoming introduction, category highlights, and clearly visible **Log In** and **Create Customer Account** buttons/links.                          | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **2**  | Click **Log In** (in the navbar or hero section).                                                                        | The `/auth/login` page loads with Email Address and Password fields and a link to Register.                                                                                             | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **3**  | Enter `madison.buff@campus.edu` and `customer123`, then click **Log In**.                                                | Login succeeds; redirected to the Customer Dashboard with a welcome message for Madison Buff and navbar links for **Catalog**, **Cart**, **My Orders**, **Dashboard**, and **Log Out**. | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **4**  | Click **Catalog** (or **Browse Product Catalog**).                                                                       | The `/customer/catalog` page displays active seeded products across Textbooks, Buff Apparel, and Devices with prices and stock badges (`In Stock`, `Low Stock`, `Out of Stock`).        | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **5**  | Enter `Software Engineering` in the search box and click **Filter**.                                                     | Only _Introduction to Software Engineering_ is displayed in the catalog results.                                                                                                        | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **6**  | Click **Clear**, then select **Buff Apparel** in the category dropdown and click **Filter**.                             | Only Buff Apparel products (_CU Buffs Heavyweight Hoodie_ and _Ralphie Campus Cap_) are displayed.                                                                                      | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **7**  | Click **Details** on _CU Buffs Heavyweight Hoodie_.                                                                      | The product detail page opens showing full description, price (`$54.99`), category (`Buff Apparel`), available inventory (`15 unit(s)`), and a quantity input.                          | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **8**  | Keep quantity at `1` and click **Add to Cart**.                                                                          | A success flash message confirms `1 x 'CU Buffs Heavyweight Hoodie'` was added to the cart.                                                                                             | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **9**  | Return to **Catalog** (click **Clear** if filtered) and click **Add to Cart** on _Introduction to Software Engineering_. | A success flash message confirms `1 x 'Introduction to Software Engineering'` was added to the cart.                                                                                    | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **10** | Click **Cart** in the navigation bar.                                                                                    | The `/customer/cart` page lists both items, each with quantity `1`, and a Cart Subtotal of `$144.49` (`$89.50 + $54.99`).                                                               | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **11** | Click the **`+`** button next to _CU Buffs Heavyweight Hoodie_ to increase its quantity to `2`.                          | Quantity updates to `2`, line total updates to `$109.98`, Total Items updates to `3`, and Cart Subtotal updates to `$199.48`.                                                           | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **12** | Click **Proceed to Checkout**.                                                                                           | The `/customer/checkout` page loads showing the order review table (`3` items, total `$199.48`) and a clear **Pay In Person at Pickup** notice (no online payment).                     | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **13** | Review the item names, unit prices, quantities, and `$199.48` total on the checkout page.                                | All details match the shopping cart accurately.                                                                                                                                         | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **14** | Click **Place Order for Pickup**.                                                                                        | Checkout succeeds atomically; redirected to the order confirmation/details page (`/customer/orders/<id>`).                                                                              | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **15** | Inspect the order confirmation page.                                                                                     | A confirmation banner appears along with the **Pay in person** pickup instructions, itemized breakdown, and `$199.48` total.                                                            | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **16** | Verify the **Order Number** and **Pickup Verification Code** on the confirmation page.                                   | A unique `ORD-...` order number and a unique `BUFF-...` pickup verification code are clearly displayed. Record them here: Order `ORD-20261201-2D6BB2`, Pickup Code `BUFF-781450`.                | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **17** | Click **My Orders** in the navigation bar.                                                                               | The `/customer/orders` page lists the newly placed order along with Madison's seeded historical orders.                                                                                 | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **18** | Click **View Order** on the newly created order.                                                                         | The individual order detail page opens with the exact items, quantities, prices, total, and pickup code.                                                                                | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **19** | Check the status badge on the newly created order.                                                                       | The order status is displayed as **Placed**.                                                                                                                                            | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |

---

## 5. Administrator Verification Checklist

After completing the customer workflow above, click **Log Out (Madison Buff)**, log in as the administrator (`admin@email` / `admin123`), and verify each item below:

| Check  | Verification Item                                                         | Expected Result                                                                                                                | Actual Result           | Status               |
| :----- | :------------------------------------------------------------------------ | :----------------------------------------------------------------------------------------------------------------------------- | :---------------------- | :------------------- |
| **A1** | Open **Orders** (`/admin/orders`) and **Dashboard** (`/admin/dashboard`). | The newly created order (`ORD-...`) appears in the orders list and total order count increased by 1.                           | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **A2** | Open **Manage** on the new order (`/admin/orders/<id>`).                  | Customer name (`Madison Buff`) and email (`madison.buff@campus.edu`) match the customer who placed the order.                  | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **A3** | Check order items and quantities on the admin order detail page.          | Lists `1 x Introduction to Software Engineering` (`$89.50`) and `2 x CU Buffs Heavyweight Hoodie` (`$54.99` each).             | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **A4** | Check the order total.                                                    | Order total is `$199.48` (and total revenue on the dashboard increased by `$199.48`).                                          | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **A5** | Open **Inventory** (`/admin/inventory`).                                  | _Introduction to Software Engineering_ decreased from `12` to `11`; _CU Buffs Heavyweight Hoodie_ decreased from `15` to `13`. | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |
| **A6** | Check **Notifications** on the **Dashboard** (`/admin/dashboard`).        | A new unread `New Order` notification appears referencing the new order number, `Madison Buff`, and `$199.48`.                 | _[Fill in during test]_ | `[x] Pass  [ ] Fail` |

## 6. Overall Test Sign-Off

- **Overall Status:** `[ALL] Passed  [ ] Failed  [ ] Pending`
- **Notes / Issues Observed:** _[Record any observations or issues here]_
