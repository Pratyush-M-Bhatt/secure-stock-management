# Secure Stock Management

**National College of Ireland**  
**MSc in Cybersecurity**

**Module:** Secure Web Development  
**Assessment:** Continuous Assessment (CA) Project  
**Lecturer:** Dr. Zakaria Sabir  

**Student Name:** Pratyush Mayankkumar Bhatt  
**Student ID:** 25242270  

**GitHub Repository:** [Secure Stock Management](https://github.com/Pratyush-M-Bhatt/secure-stock-management)

## Project overview

Secure Stock Management is a Django application for tracking inventory, stock movements, suppliers, and purchase orders. Stock Staff can browse and filter inventory. Stock Managers can manage stock and record purchases according to their assigned permissions. Stock increases when an order is marked as received. Only Inventory Admin can view Movement history when assigned the required permission.

## Security controls

- Authenticator-based MFA protects enrolled accounts. Django Axes applies a five-failure limit and a 60-second cooldown in the local demo.
- Django views enforce role permissions, and CSRF validation rejects stock deletion requests without a token.
- Django ORM queries bind inventory search values as parameters. Django templates escape stock names when rendering the inventory table.
- Forms validate quantities and SKUs. Stock adjustments update quantities and movement records together.

## Project structure

| Path | Purpose |
| --- | --- |
| `stocksite/manage.py` | Runs migrations, tests, and the local development server. |
| `stocksite/stocksite/` | Contains project settings and URL routes. |
| `stocksite/inventory/models.py` | Defines stock items, movements, suppliers, and purchase orders. |
| `stocksite/inventory/forms.py` | Defines inventory and purchase order forms. |
| `stocksite/inventory/views.py` | Handles inventory actions, movement history, and draft orders. |
| `stocksite/inventory/admin.py` | Configures the inventory models in Django Admin. |
| `stocksite/inventory/templates/inventory/` | Contains the application templates. |
| `stocksite/inventory/migrations/` | Contains database schema migrations. |
| `stocksite/inventory/tests.py` | Contains automated inventory checks. |
| `stocksite/inventory/test_xss_protection.py` | Checks that stock names containing HTML are escaped in the inventory list. |

## Local setup on Windows

From the repository root, open PowerShell and create a virtual environment:

```powershell
py -m venv .venv
```

The setup was verified on Python 3.12. Install the pinned Django and MFA dependencies and generate a local secret key before applying migrations:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DJANGO_SECRET_KEY = .\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
.\.venv\Scripts\python.exe .\stocksite\manage.py migrate
.\.venv\Scripts\python.exe .\stocksite\manage.py createsuperuser
.\.venv\Scripts\python.exe .\stocksite\manage.py runserver
```

Open the [inventory dashboard](http://localhost:8000/stock/). Use [Django Admin](http://localhost:8000/admin/) to configure local users and permissions.

### Movement history access

The inventory app restricts Movement history (`/stock/history/`) to users in the `Inventory Admin` group who have the `inventory.view_stockmovement` permission. The dashboard uses the same rule for the sidebar link and each item's **History** button. Signed-in users without access, including Stock Managers and the developer superuser outside that group, receive HTTP 403 when they open the URL directly.

For a fresh database, create the `Inventory Admin` group in Django Admin, grant it **Can view stock movement**, and assign the inventory administrator to that group.

## Development log

## 15 November 2026
- Set up the Django project in VS Code on Windows.
- Created the inventory app and applied the database migration for StockItem.
- Registered StockItem in Django Admin and saved a sample Hammer record.
- Configured Stock Staff with view-only access and Stock Managers with permission to view, add, edit, and delete stock items.

## 22 November 2026

- Tested the Stock Staff account in Django Admin and confirmed it could view the Hammer record with read-only fields.
- Tested the Stock Managers account in Django Admin and confirmed it could edit and save a stock item.
- Built a stock list at `/stock/` that requires sign-in and the `inventory.view_stockitem` permission.
- Confirmed locally that the styled table displays the Hammer record with its SKU, quantity, and reorder level.

## 23 November 2026

- Added a Django form, view, and URL for creating stock items at `/stock/add/`. The view requires sign-in and the `inventory.add_stockitem` permission.
- Moved `stock_add.html` into the app's template folder beside `stock_list.html` after Django reported a missing template.
- Added a navy sidebar with an Inventory link and an Inventory Dashboard heading. Confirmed locally that the table still displays Hammer (HAM-001), quantity 20, and reorder level 5.

## 26 November 2026

- Tested the dashboard summary cards and icons in the local development environment.
- Confirmed that Stock Managers can add an item from the dashboard and that the inventory totals update after saving.
- Confirmed that the Stock Staff dashboard hides the add button and that opening `/stock/add/` directly returns HTTP 403.
- Prepared the stock edit view, route, form template, and dashboard link locally.

## 27 November 2026

- Verified that a manager can edit stock and that Staff receive HTTP 403 when opening Edit and Delete URLs directly.
- Added a Delete confirmation page and updated the Edit form layout.
- Verified locally that the dashboard loads the three SVG warehouse illustrations.
- Added a shared stock sign-in page and a logout icon to the inventory dashboard.
- Implemented Stock In and Stock Out locally with a permission-controlled adjustment form and a transaction that saves the new quantity and movement record together.
- Confirmed locally that the dashboard displays the Adjust stock action for an account with the required permission.

## 28 November 2026

- Added dashboard search by item name or SKU for Stock Staff and Stock Managers.
- Added All, Low stock, and Out of stock filters, with a Clear filters link to restore the full inventory list.
- Kept the summary cards based on the full inventory while the table is filtered.
- Verified SKU search and stock status filtering on the Stock Staff dashboard.
- Added SKU search and Stock in / Stock out filters to Movement history for users with the `inventory.view_stockmovement` permission.
- Verified as Stock Manager that `HAM-001` returned two Stock out records and three Stock in records, and that Clear filters restored all six movements.

## 29 November 2026

- Added supplier records and an optional supplier field on stock items.
- Added permission-controlled draft purchase orders. Saving a draft leaves available stock unchanged.
- Built a Purchase Orders dashboard with status counts, status filters, and search by order number, supplier, item name, or SKU.
- Added purchase orders and stock movements to Django Admin. Admins with the required permissions can edit draft order quantities or delete drafts. Stock movement records are read-only.
- Verified locally that Draft #1 appeared on the Purchase Orders dashboard and that its quantity reflected the change made in Django Admin.


## 30 November 2026

- Verified login and logout redirects and confirmed that Stock Staff can browse inventory but receive HTTP 403 on manager-only pages.
- Confirmed in the browser that a blank Name blocks submission and that Django rejects a duplicate SKU. The original item remained in inventory.
- Tested the Add stock item view on an isolated copy using Django 5.2.19. Blank names, blank SKUs, negative quantities, and nonnumeric quantities produced field errors and created no stock items. A valid submission succeeded, and the test data was rolled back.

## 1 December 2026

- On an isolated copy of commit `b18b8ea`, opening the delete confirmation returned HTTP 200 and preserved the item. Submitting the deletion without a CSRF token returned HTTP 403 and also preserved the item.
- The Django 5.2.19 test suite ran one test, which passed. Bandit 1.9.4 scanned 713 lines and reported zero findings and zero scan errors.
- A review of tracked files for common credential patterns found no candidate secrets after review. The review covered the checked-out revision.

- Added authenticator-app two-factor sign-in and verified locally that a Stock Manager could complete QR enrollment and sign in with a six-digit code.
- Added Account Security to the inventory sidebar and a permission-aware Back to Inventory link on the account security screens.
- Updated the password and authenticator-code screens with a responsive warehouse-themed layout and added a Show/Hide password control to the password step.

## 2 December 2026

- Published the purchase-order workflow. Managers can choose a supplier for each order, enter the required unit cost in EUR, and review line and order totals.
- New purchases are recorded as Ordered. Receiving an order adds its quantities to stock and records a stock movement. Submitting the receipt again leaves stock unchanged.
- The purchase-order list shows a supplier follow-up reminder when an order is still Ordered seven days after its order date.

## 3 December 2026

- Verified that inventory search binds user input as a SQL parameter and treats search punctuation literally.
- Checked XSS protection in the inventory search field and the stock table. Both displayed the harmless HTML sample as text.
- Confirmed that a delete POST without a CSRF token returned HTTP 403 and preserved the item.
- Tested server-side input validation for blank names, oversized and duplicate SKUs, invalid quantities, and stock withdrawal limits. Invalid withdrawals left the balance and movement history intact.
- Verified PBKDF2-SHA256 password hashing for the demo Stock Staff account. Failed sign-ins for an existing username and an unknown username displayed the same error.
- Verified role separation. Stock Staff received HTTP 403 on Add Stock. Stock Manager retained stock permissions. Both roles were denied access to the Django Admin Users page.
- Checked that the four demo accounts had empty first-name, last-name, and email fields.
- Confirmed authenticator-based two-factor sign-in for both demo stock roles and verified that reopening Inventory after logout redirected to login.
- Verified that an expired session redirected to login. Tested the session and CSRF cookie `Secure` flags with simulated HTTPS, and checked the local login response for framing, content-type, and caching headers.
- Recorded 15 passing inventory tests on Windows and 14 passing tests in the GitHub revision `a34c55d`. The Windows run included an additional standalone SQL parameterization test.

## 6 December 2026

### Local setup and test results

| Check | Observed result |
| --- | --- |
| Windows setup | Created a Python 3.13 virtual environment, installed the pinned dependencies, and started Django from the final project folder. |
| Database migrations | Django reported 31 pending migrations on first startup. Applied the migrations and restarted the application. |
| Signed-out access | Opening `/stock/` redirected to `/account/login/?next=/stock/`. |
| Developer sign-in | The fresh database initially had no users. After creating the local developer account, sign-in opened Inventory and the empty dashboard displayed zero stock items and its empty-state message. |
| Movement history route | Confirmed the route is `/stock/history/`. Observed HTTP 403 when opening it directly during the local access check. |
| Final code and system check | Used the Inventory Admin role check for direct access, the sidebar link, and per-item History buttons. Django's system check reported no issues after both files were updated. |
| GitHub publication | Pushed both the view and template in commit `03576fd`. The database backup was excluded from that commit. |

### Checks still open

| Topic | What’s still open |
| --- | --- |
| **Broken Authentication** | Retest the published revision and capture whether the correct password is blocked during the cooldown. The local browser test confirmed the lockout message and successful sign-in after the cooldown. |
| **Movement history permissions** | On the published revision, capture browser evidence showing that Inventory Admin can open the page and that the developer and Stock Manager accounts have hidden links and receive HTTP 403 on direct access. |

## 7 December 2026

- Enabled Django Axes 9.1.0 with a five-failure limit and a 60-second cooldown. Applied all ten Axes migrations locally.
- Observed the temporary lockout message on the local login page and confirmed that Stock Staff could sign in again after the cooldown.
- Published the dependency and settings on `main` in revision `88ee886`. The browser observations came from the local setup.

- Added the [automated XSS escaping test](stocksite/inventory/test_xss_protection.py) in commit [`592ae74`](https://github.com/Pratyush-M-Bhatt/secure-stock-management/commit/592ae74).

## Automated inventory tests

The 7 December Windows run reported **16 tests passed** (`Ran 16 tests in 0.865s`, `OK`). The XSS test verifies that the inventory response contains the escaped stock name and omits the raw script markup. The suite also checks SQL parameter binding and literal punctuation in search, role permissions, tokenless stock deletion, input validation, and stock withdrawal limits.

## Fresh-clone verification (1 December 2026)

Verified application revision `10e8500` on Linux with Python 3.12.14, Django 5.2.19, and django-two-factor-auth 1.18.1. A clean SQLite database was created with migrations and a temporary environment-based secret key. Django reported five W042 warnings about implicit primary keys.

| Check | Observed result |
| --- | --- |
| Role permissions | Signed-out inventory access redirected to login. Stock Staff could view Inventory and received HTTP 403 on Add, Edit, and Delete. Stock Manager could open all three pages. |
| CSRF | Opening delete confirmation preserved the item. A delete POST without a CSRF token returned HTTP 403 and also preserved it. |
| MFA | With an enrolled test account, the correct password alone and an incorrect code both left Inventory inaccessible. A valid code completed sign-in and allowed access. The invalid-code check used a test-only throttle override to allow an immediate retry. |
| Sign-in notifications | Pending on the submission revision. The notification implementation was absent from the cloned revision. |
| SAST | Bandit 1.9.4 scanned 710 lines under `stocksite`, reporting 0 findings and 0 scan errors. |

Run the inventory test suite with `python stocksite/manage.py test inventory` after installing the dependencies and setting `DJANGO_SECRET_KEY`.

## Security validation checklist

Use disposable records in the local development environment. Record the expected result, actual result, and evidence for each check.

- [x] Login and logout: verified on GitHub commit `cf0606b` with the Django 5.2.19 test client and CSRF checks enabled. Inventory returned HTTP 302 to login when signed out, HTTP 200 after signing in with inventory access, and HTTP 302 to login after logout.
- [x] Role permissions: verified on commit `cf0606b` with the Django 5.2.19 test client and temporary role groups. Stock Staff received HTTP 200 on inventory and the combined SKU and stock-status filter returned the expected item. Stock Staff received HTTP 403 on direct requests to add, edit, delete, adjust stock, movement history, list orders, and create orders. On that revision, a Stock Manager with the movement view permission received HTTP 200 on Movement history. The 6 December update introduced the Inventory Admin group requirement.
- [x] Form and URL validation: blank names and SKUs, duplicate SKUs, and invalid quantities were rejected. Rejected submissions created no stock items. Browser checks returned HTTP 404 for both a nonnumeric item ID and a numeric ID with no matching stock item.
- [x] Stock integrity: automated tests verified that an excessive withdrawal preserved the balance and movement history, while withdrawing the available quantity reduced the balance to zero and recorded a movement.
- [x] SQL injection prevention for inventory search: automated tests verified bound search parameters and literal punctuation handling.
- [x] CSRF on stock deletion: a delete POST without a token returned HTTP 403 and preserved the item.
- [x] XSS protection for stock names: the automated test confirmed that the inventory list HTML-escapes a stored stock name containing script markup.
- [ ] Final review: rerun Bandit on the submission revision, review tracked files for secrets, and record the results for the demo.

## Contributions and references

Pratyush Mayankkumar Bhatt developed the inventory workflows, role checks and security verification described in the development log. The project uses [Django](https://www.djangoproject.com/), [django-two-factor-auth](https://github.com/jazzband/django-two-factor-auth), [django-axes](https://github.com/jazzband/django-axes), and [Bandit](https://github.com/PyCQA/bandit) for static analysis.
