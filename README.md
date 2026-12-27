# POS Employee Customer Restriction (Odoo 20)

## What it does

- Adds `POS Assigned Employee` to Contacts (`res.partner`).
- Adds three options to Point of Sale configuration:
  - Restrict Customers by Employee (disabled by default).
  - Allow Unassigned Customers (enabled by default).
  - Allow POS Managers to See All Customers (enabled by default).
- Uses the native `pos_hr` employee login and cashier switching flow.
- Filters the Partner List and cashier-specific lazy customer searches.
- Validates customer assignment when a POS order is processed on the server.

## Dependencies

- `point_of_sale`
- `pos_hr`
- `hr`

The POS must have **Employees** enabled and employees must be assigned one of
Odoo POS roles (Manager, Cashier, Restrictive, or Supervised) in the POS config.

## Installation

1. Copy this folder into an addons path, for example `custom_addons/`.
2. Restart Odoo.
3. Update the Apps List.
4. Install **POS Employee Customer Restriction**.
5. Open Point of Sale > Configuration > Point of Sale.
6. Open the target POS configuration and enable **Employees** / employee login.
7. Add the relevant HR employees to the POS employee roles.
8. Enable **Restrict Customers by Employee**.
9. Choose whether unassigned customers are shared and whether POS managers see all.
10. Open Contacts and set **POS Assigned Employee** on each restricted customer.
11. Close and reopen the POS session so the updated POS assets/configuration are loaded.

## Expected behavior

| Customer assignment | Cashier A | Cashier B | POS Manager (if enabled) |
|---|---:|---:|---:|
| Assigned to A | Visible | Hidden | Visible |
| Assigned to B | Hidden | Visible | Visible |
| Unassigned, sharing enabled | Visible | Visible | Visible |
| Unassigned, sharing disabled | Hidden | Hidden | Visible |

## Important security limitation

Odoo's native `pos_hr` PIN login is validated in the browser against PIN hashes
that are loaded to the POS client. The POS order payload also contains the
selected `employee_id`. A browser-controlled employee ID is not, by itself,
a cryptographically authenticated identity on the server.

This addon filters the UI, applies the same restriction to server-side lazy
customer searches when `current_cashier_id` is supplied, and validates the
employee/customer combination when processing orders. However, with shared POS
backend credentials and PIN-only cashiers, this is not a hard confidentiality
boundary against a technically malicious user who can forge RPC requests.

If customers' data must be inaccessible through direct RPC/DevTools, add a
server-authenticated cashier login (short-lived signed token bound to POS
session and employee) or use a separate authenticated Odoo user per cashier
with appropriate record rules. Do not treat frontend filtering as data
security.

## Tests

The addon includes TransactionCase tests for assignment fields, shared
customers, non-shared unassigned customers, and configuration defaults.
Run on an Odoo 20 test database:

```bash
./odoo-bin --addons-path=addons,custom_addons \
  -d test_pos_employee_customer_restriction \
  -i pos_employee_customer_restriction \
  --test-enable --stop-after-init \
  --log-level=test
```

These tests must be executed on the target Odoo 20 checkout. The source archive
provided for implementation contains selected addon source folders, not the
complete Odoo runtime or a running PostgreSQL database, so it cannot execute
Odoo integration tests in this build environment.
