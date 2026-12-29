# Roles and permissions

How access works in the ERP, and how to change it. Current as of 9 Dec 2026. The code is the source of
truth: `erp-backend/app/core/rbac.py` and `erp-frontend/src/lib/roles.js` (kept in step by hand).

## The six roles

| Label (what people see) | Key in code / database | Shipped screens |
|---|---|---|
| CEO | `ceo` | Everything, always. Cannot be edited |
| Operation & Finance | `finance` | Dashboard, quotations, projects, all finance screens, CRM, vendors, POs, procurement, warehouse, crew & incentives, sales report, workspace, chat |
| Marketing & Client Relations | `sales` | Dashboard, quotations, projects, CRM, Google Calendar, cron, sales report, finance & invoicing, P&L, receivables, events, workspace, chat |
| Experience Design & Editing | `experience` | Dashboard, projects, events, invitation templates, workspace, chat. No money screens |
| Project Manager | `pm` | Dashboard, projects, P&L, budgeting, vendors, POs, procurement, warehouse, events, templates, workspace, chat |
| Team Member | `team` | Workspace and chat only |

History: before 8 Dec 2026 the roles were CEO, Finance, PM, Sales & Marketing, Warehouse & Ops and Team.
Warehouse & Ops was merged into Finance (renamed Operation & Finance); Sales & Marketing was renamed;
Experience Design & Editing is new. Internal keys did not change except the new `experience`. The
`warehouse` value remains in the Postgres `user_role` enum but nothing uses it (Postgres cannot drop an
enum value cheaply). Migration `w1f4b6d8e930` moved any warehouse user to finance.

## Two layers

1. **Screens (modules).** Which screens a role may open. The API returns the list from `/auth/me`, the
   sidebar is built from it, and every API route checks it, so hiding a menu is never the only protection.
2. **Actions.** What a role may do on a screen it can open (approve a payment, dispatch stock, publish an
   invitation). `ROLE_ACTIONS` in `rbac.py`. This is the client's access policy (their feedback deck, slide 8:
   a PM can raise a PO or cash advance but cannot approve it; approvals are Finance's). **Not editable from
   the screen**; changing it is a decision with the client, then a code change plus tests.
   Action `edit_document_settings` (29 Dec 2026): change the logo, colours, payment box, contacts and signatures
   printed on invoices and quotations. CEO and Operation & Finance only; everyone signed in can read the settings
   because every PDF needs them. See [Document-Look.md](Document-Look.md).

## Letting the CEO change screens (live since 7 Dec 2026)

- ERP sidebar, **Role permissions** (CEO only): tick screens per role, Save, or Reset to the shipped set.
- Saved rows live in table `role_module_access` (migration `v9e3a5c7d829`). A role with no row uses the
  shipped set in `ROLE_MODULES`. Reset deletes the row.
- The API loads the rows at start-up and after each save, in memory, **one worker only** (a second worker
  would need to reload from the table on each request). It **refuses to start** if the rows cannot be read.
- `users` and `permissions` screens can never be granted to anyone but the CEO.
- Every save or reset is in the audit log (`role_modules.update`, `role_modules.reset`).
- Production state: the CEO matrix checked on 8 Dec 2026 showed screens per role of ceo 26, finance 23,
  pm 12, sales 13, experience 6, team 2.

## Recipes

**Change what a role's screens are by default.** Edit `ROLE_MODULES` in `rbac.py` and the matching list in
`roles.js`, run the tests (`tests/test_access_policy.py`, `tests/test_auth_rbac.py` fail loudly when the two
drift), deploy. Roles with a saved row in `role_module_access` keep their saved set until Reset.

**Add a new screen.** Add its key to `MODULE_CATALOGUE`, wire the route guard in the API and the page in
`erp-frontend`, then decide which roles get it by default.

**Add a role.** Add the member to the `Role` enum (`erp-backend/app/domain/masters/models.py`), an Alembic
migration that adds the value to the Postgres `user_role` enum (`ALTER TYPE ... ADD VALUE`, outside a
transaction block, see `w1f4b6d8e930` for the pattern), entries in `ROLE_META`, `ROLE_MODULES` and
`ROLE_ACTIONS`, the same in `roles.js`, the seed users in `app/seed/chart.py`, and update the tests that
count roles. Then the Users screen offers it.

**Not the same thing:** the website admin (`/admin`) has its own accounts, outside this role system. See
`docs/Website-Admin-Guide.md`.
