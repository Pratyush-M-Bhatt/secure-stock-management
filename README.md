# Secure Stock Management

## Project overview

Secure Stock Management is a Django application for tracking inventory, stock movements, suppliers, and draft purchase orders. Stock Staff can browse and filter inventory. Stock Managers can manage stock and create draft purchase orders according to their assigned permissions. Saving a draft leaves available stock unchanged.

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

## Local setup on Windows

From the repository root, open PowerShell and create a virtual environment:

```powershell
py -m venv .venv
```

Dependency installation on a fresh clone is pending verification. After installing the project dependencies into the virtual environment, run:

```powershell
$env:DJANGO_SECRET_KEY = .\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
.\.venv\Scripts\python.exe .\stocksite\manage.py migrate
.\.venv\Scripts\python.exe .\stocksite\manage.py createsuperuser
.\.venv\Scripts\python.exe .\stocksite\manage.py runserver
```

Open the [inventory dashboard](http://127.0.0.1:8000/stock/). Use [Django Admin](http://127.0.0.1:8000/admin/) to configure local users and permissions.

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

## Security validation checklist

Use disposable records in the local development environment. Record the expected result, actual result, and evidence for each check.

- [x] Login and logout: verified on GitHub commit `cf0606b` with the Django 5.2.19 test client and CSRF checks enabled. Inventory returned HTTP 302 to login when signed out, HTTP 200 after signing in with inventory access, and HTTP 302 to login after logout.
- [x] Role permissions: verified on commit `cf0606b` with the Django 5.2.19 test client and temporary role groups. Stock Staff received HTTP 200 on inventory and the combined SKU and stock-status filter returned the expected item. Stock Staff received HTTP 403 on direct requests to add, edit, delete, adjust stock, movement history, list orders, and create orders. A Stock Manager with the movement view permission received HTTP 200 on Movement history.
- [x] Form and URL validation: blank names and SKUs, duplicate SKUs, and invalid quantities were rejected. Rejected submissions created no stock items. Browser checks returned HTTP 404 for both a nonnumeric item ID and a numeric ID with no matching stock item.
- [ ] Stock integrity: verify that invalid withdrawals leave both the item quantity and movement history unchanged. Confirm a valid adjustment records the before and after quantities and the user.
- [ ] SQL injection prevention: review item lookups and search filters for parameterized ORM usage, check for raw SQL assembled from request input, and verify that a SKU containing an apostrophe is handled as literal search text.
- [ ] CSRF and delete confirmation: rerun the automated check for a delete POST without a CSRF token. Confirm it returns HTTP 403 and preserves the item. Verify that opening the confirmation page preserves the item.
- [ ] Final review: rerun the Django tests and Bandit, review tracked files for secrets, and record the results for the demo.
