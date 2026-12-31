# Oscenia: where things stand (go-live status)

**Written 17 Oct 2026.** If you are picking this up cold, read this first, then
[`deploy/vps/README.md`](../deploy/vps/README.md) (how production runs) and
[`finance-backend/STATUS.md`](./finance-backend/STATUS.md) (the backend's history).

## Current state (updated 30 Dec 2026)

| | |
|---|---|
| Live release (static files) | `/var/www/oscenia/releases/20261231-212259` (sender and billing addresses; ERP bundle `index-CqvWAdiT.js`; previous, the rollback target: `20261230-233950` Cash Flow, then `20261230-233254` frozen look / chat / Add project, then `20261230-224400` payment box on quotations, then `20261230-223812` neater PDF facts block, then `20261229-184146` document look, then `20261228-160640`, `20261218-155441`). Backend code was also replaced on 29 Dec (previous copy `/srv/oscenia/erp-backend.prev`); Nginx unchanged |
| Alembic head on the server | `c7f0b2d4e596` (company and client addresses). Before it: `b6e9a1c3d485` (CEO in the workspace + company #general), `a5d8f0b2c374` (document_look_versions, doc_look_id on quotations and invoices), `z4c7e9a1b263` (document_settings table, quotation line details and qty label), `y3b6d8f0a152` (website categories, logos, testimonials, inquiries). Chain before that: `x2a5c7e9f041` website admin, `w1f4b6d8e930` roles, `v9e3a5c7d829` role permissions |
| ERP roles | six: CEO, Operation & Finance, Marketing & Client Relations, Experience Design & Editing, Project Manager, Team Member. See [Roles-and-Permissions.md](Roles-and-Permissions.md) |
| Website admin | `/admin`, separate accounts (Services projects, client logos, testimonials). One admin: `madocks.ai@gmail.com`. See [Website-Admin-Guide.md](Website-Admin-Guide.md) |
| Backups | **manual only**, in `/srv/oscenia/backups` (`pre-role-permissions-*`, `pre-role-rename-*`, `pre-site-admin-*`, `pre-pdf-website-changes-20261210-230132`, `before-document-look-20261229-184004`). No scheduled backup yet; `deploy/vps/backup-db.sh` takes one |
| Code | **On GitHub, matching production.** GitHub `main` (`Sairaj2807/oscenia`) was fast-forwarded on 14 Dec 2026 to include the whole chain `feature/role-permissions` > `feature/role-rename` > `feature/site-admin` > `feature/pdf-website-changes`, and has had every deploy since (`47ddfb0` logos and music, `b5379be` QR camera, `1bac988` marquee, `d29f57c` tiles, `2756280` quotation client picker, `84e798f` document look, then docs commits). Pushing works from the 14 Dec machine (the earlier HTTP 403 no longer happens). Working clone there: `D:\Transfer\other\Oscenia-monorepo` (the 10 Dec machine used `C:\Users\grain\Desktop\Graindigits_master\Master\Oscenia-monorepo`). New work goes on a short-lived branch off `main` |
| How to deploy / roll back | [DEPLOY-RUNBOOK.md](DEPLOY-RUNBOOK.md). History: [CHANGELOG.md](CHANGELOG.md) |
| Standing constraints | `fyers_v2` untouched; weekday 09:00-15:45 IST freeze (owner overrides per deploy); Brand A-F placeholders; no secrets in files |

## Website changes from the client's PDF (live since 10 Dec 2026)

Deployed 10 Dec 2026 at 23:01 IST: the four event categories (Home cards, `/categories/<slug>` pages), editable
client logos and testimonials, event videos (hover preview, player) and a photo lightbox, the "Scroll to
continue" prompt, and the Start Your Event form, which now saves and emails every inquiry to
official@, marissa@ and evelyne@osceniaevents.com over the madocks.ai Gmail SMTP login (settings in
`/srv/oscenia/api.env`, never in git). Details: [CHANGELOG.md](CHANGELOG.md), [Website-Admin-Guide.md](Website-Admin-Guide.md).
Open: the real client logos, testimonials, project names and content still have to be entered in `/admin`
(placeholders show until then); the Gmail app password was shared in chat, so rotate it; the real form-to-three-
inboxes path has not been exercised end to end (only the SMTP login was tested, to the sender account).

## Changes since 10 Dec 2026 (all live; details in [CHANGELOG.md](CHANGELOG.md))

- **14 Dec, website:** portfolio logos shown large on their own transparent background (no gold disc); the site's
  ambient music fades out while a video with sound plays and back in afterwards.
- **14 Dec, ERP:** Events > Check-in > Scan QR reads guest QR codes with the real device camera (new `jsqr`
  dependency). Tested headless only: **try it on a real phone with a printed QR before event day** (also the
  browser's built-in `BarcodeDetector` path, which the test browser did not have).
- **18 Dec, website:** the Home client-logo marquee is seamless (no blank space, no snapping, no pop-in); Services
  tiles and the case-page hero fit phones and tablets (name and logo no longer cut off). Both were checked in
  Chromium, WebKit and Firefox but **not on real Safari or iPhones**: ask the client to confirm.
- **28 Dec, ERP:** the New Quotation form's Client box is now a dropdown of saved clients. Before, it was typed text
  matched to a saved client by exact name, so a typo or an unsaved client failed with "Cannot raise that quotation /
  has no server key". Not yet tried with a real client on the live ERP: ask the client to confirm. A client must exist
  under CRM & Clients first. How-to for staff: [Quotation-Guide.md](Quotation-Guide.md); a client-facing PDF of it
  was made for the owner to pass on (kept in the workspace folder, not in git).
  Purchase orders, procurement requests and delivery orders were checked for the same fault and do not have it: their
  forms already pick the vendor and project from dropdowns (`PurchaseOrders.jsx`, `Procurement.jsx`, `Warehouse.jsx`).
  The only free-text field there is the procurement "Requester name", which is a name on the voucher, not a lookup.
- **29 Dec, ERP and backend:** Quotations > **Document look** (CEO and Operation & Finance): company-wide logo (size,
  position, colour treatment, background removal, watermark), colours, optional letterhead picture, bank box for
  invoices, footer contacts (WhatsApp, email, website) and up to six saved signatories (drawn or uploaded) printed on
  invoices and quotations. Quotation lines gained a multi-line description and a text quantity (display only; invoices
  have no line items in the ERP, so they do not). Footer now on every page, long quotations break onto more pages.
  Built from the client's invoice-generator reference. **Open:** the bank and contact fields and the signatures are
  empty until the client enters them; not yet tried by a real user on live; PO, delivery order, voucher and P&L PDFs
  take the colours, logo and footer but have no payment box or signature row. See [Document-Look.md](Document-Look.md).
  The client-facing Quotation guide PDF was rebuilt on 29 Dec (8 pages: adds line details/qty, Document look, sample
  invoice and agreement); it lives in the workspace folder, not in git, and the 28 Dec version is kept beside it.
- The test scripts and before/after pictures for the marquee and the tile fix are kept outside git, in the
  workspace folder next to the repo (`marquee-fix-evidence`, `mobile-tile-fix-evidence`).

## Asked for by the client, not built yet

The client's later list (after the QR check-in, which they need first): a **cash-flow view/report with filters**
(the Cash page only shows balances today); an **internal task workspace connected to Google Calendar** (a
`workspace/` page and a Google Calendar page exist; task-to-calendar sync does not). The journal pop-up with the
two receipt dates, the less cluttered journal list, the Google Calendar page under CRM & Clients, the chat reply
with a quote block and the PO pipeline in Vendor Management already exist in the code: they still need walking
through on the live ERP with a real login (nobody has done that yet) to confirm each behaves as the client expects.

## In one paragraph

The marketing website, the ERP and its API are **live on one domain, `https://osceniaevents.com`**, on a
shared VPS. `/` is the website, `/erp/` is the ERP, `/api/*` is the API. Sign-in is real: there are no demo
accounts and no offline mode in the deployed build. On 17 Oct one user existed (the CEO, Sairaj Bangar). **There are
no scheduled backups**, the AI minutes key is not set, and GitHub `main` matches production as of 18 Dec 2026 (it was behind from 10 to 14 Dec).

## What is live

| URL | What | Served by |
|---|---|---|
| `https://osceniaevents.com/` | marketing website | Nginx, static, `/var/www/oscenia/site` |
| `https://osceniaevents.com/erp/` | ERP single-page app | Nginx, static, `/var/www/oscenia/site/erp` |
| `https://osceniaevents.com/api/*`, `/health` | ERP API (FastAPI) | Nginx → `127.0.0.1:8010` → `oscenia-api.service` |
| (private) | PostgreSQL 16, database `oscenia_erp` | `127.0.0.1:5432`, localhost only |

The server also runs unrelated production services (trading, Telegram, a CRM, OpenVPN, OpenLiteSpeed). None
of them was stopped or restarted. See [`deploy/vps/README.md`](../deploy/vps/README.md) for the wiring,
limits (700 MB cap, lowest kill priority), swap, paths and rollback.

## What was done (all dated 17 Oct 2026)

**Repository**
- This folder is now the repo root. The site moved to `website/` (history kept as renames); the ERP came in as
  `erp-frontend/` (React) and `erp-backend/` (FastAPI), with `deploy/`, `docs/` and CI.
- The committed ERP build (`public/erp`) and the Vercel files are gone: bundles are built from source.
- **On GitHub since 21 Oct 2026:** branch `feature/erp-integration` (14 commits) was fast-forwarded into `main` (it sat directly on
  `eab6848`, the old website), so `main` is now the monorepo and keeps every commit. The branch is kept on GitHub as well.

**Real login only**
- Demo mode (offline sign-in, demo accounts, the role switcher, the "Prototype" badge) exists only under
  `vite dev` and the test suites. `import.meta.env.PROD` removes it from every built bundle.
- Pages are guarded by role. A failed data load shows an error with a retry, never stand-in figures.
- First user: the CEO, created on the server. Everyone else is added from the **Users** screen.

**Access control on the server** (the main security fix)
- About 70 read routes and 14 writes used to answer any signed-in user. They now check the caller's modules
  against one table, `erp-backend/app/core/access.py`. `tests/test_access_policy.py` (423 cases) fails if a route
  is left open, so the next endpoint cannot slip through.
- Not row-level scoping: a role that holds a module sees that module's data company-wide (see decisions below).
- A refused collection loads as empty instead of failing the whole first load. This also fixed Sales and
  Warehouse logins, which never loaded any data before.

**Production setup** (native, no Docker; the box is shared and keeps Nginx on 80/443)
- PostgreSQL 16 (apt, tuned small), the API as a sandboxed systemd service, a 2 GB swapfile with
  `swappiness=10`, a new Nginx site config with the Certbot lines unchanged, static builds shipped as releases
  with an atomic symlink switch. Details and rollback: `deploy/vps/README.md`.
- The Docker + Caddy stack in `deploy/` was built and run locally and works; it is for local rehearsal or a
  future dedicated server. It cannot run on this VPS.

**Bugs found only by testing the real setup, and fixed**
1. The ERP bundle shipped with its API address rewritten to `C:/Program Files/Git/api/v1` by Git Bash. The
   shipping script now disables that rewrite and refuses such a bundle.
2. The Project P&L and Profit Simulator crashed on an empty database (a new install has no projects). Both now
   show "No projects yet"; the render check has a fourth pass on an empty database.
3. `/about/` and `/services/` answered 403 (real folders share the pages' names). The old production config did
   too. Fixed in the new one.
4. A relative API base (`/api/v1`) threw "Invalid URL" in the browser; the Node tests could not see it.
5. The e2e scripts and one backend test pointed at the old `erp-prototype/` folder; fixed.

## Role permissions (7 Dec 2026)

The CEO can choose which screens each role may open: **Role permissions** in the ERP sidebar (CEO only).
Saved rows live in `role_module_access` (migration `v9e3a5c7d829`); a role with no row uses the shipped
set in `erp-backend/app/core/rbac.py`. The API loads the rows at start-up and after each save, one worker
(a second worker would have to reload from the table per request), and **refuses to start** if they cannot
be read. Every save or reset is in the audit log (`role_modules.update` / `role_modules.reset`). Approvals and
other button-level permissions (`ROLE_ACTIONS`) are **not** editable yet; that is the next step.

Shipped by hand on 7 Dec 2026 during trading hours, on the owner's explicit instruction: database backup
`/srv/oscenia/backups/pre-role-permissions-*.sql.gz`, backend swapped (previous code in
`/srv/oscenia/erp-backend.prev`), ERP release `20261207-123635` (website copied unchanged from
`20261017-172415`, which is also the one-line rollback target). `fyers_v2` was not touched.

## Role names (8 Dec 2026)

The ERP now has six roles: **CEO**, **Operation & Finance**, **Marketing & Client Relations**,
**Experience Design & Editing**, **Project Manager** and **Team Member**. Warehouse & Ops was merged into
Finance (now Operation & Finance, which also holds the warehouse screens and the stock and delivery-order
actions); Sales & Marketing was renamed; Experience Design & Editing is new (dashboard, projects, events,
invitation templates; it may publish invitations and design templates, with no money access).

Internal keys are unchanged (`finance`, `sales`, `pm`, `team`, `ceo`) except the new `experience`; the
`warehouse` value stays in the Postgres `user_role` enum but nothing uses it. Migration `w1f4b6d8e930`
moves any `warehouse` user to `finance` and folds a customised Warehouse screen list into Finance's.
Production had no Warehouse or Sales users, so nobody changed role. Shipped on 8 Dec 2026 on the owner's
explicit override of the trading-hours freeze: backup `/srv/oscenia/backups/pre-role-rename-*.sql.gz`,
previous backend in `/srv/oscenia/erp-backend.prev`, ERP release `20261208-104403` (rollback: relink
`site` to `20261207-123635`). `fyers_v2` was not touched.

## Website admin (9 Dec 2026)

`/admin` on the public site edits the Services portfolio (tiles and case pages, English and
Indonesian text, images, order, hide/delete). Separate sign-in from the ERP; first admin
`madocks.ai@gmail.com`. Migration `x2a5c7e9f041`; DB backup `pre-site-admin-20261209-104110`. Extended on 10 Dec 2026
with client logos, testimonials and event videos (see the section above). Full guide: [Website-Admin-Guide.md](Website-Admin-Guide.md).

## How it was verified

| Check | Result |
|---|---|
| Backend `pytest` (full suite, Python 3.14) | 2,125 passed, 4 failed; the 4 were my policy contradicting earlier decisions or a shared-client test bug, all fixed and rerun |
| New access-policy tests | 423 passed |
| `ruff check`, `mypy app` (strict) | clean |
| Frontend `npm run verify` (1,147 checks) + `verify:role-load` | pass |
| `npm run verify:render` (every route, 4 passes incl. empty database, Bahasa) | pass |
| Finance click-through `finance-live-e2e.mjs` | 55 of 55 |
| Production-build browser check on the Docker stack (`stack-e2e.cjs`) | 18 of 18 |
| Browser check on the **live domain** as the CEO | sign-in works, demo login refused, all 27 ERP screens render on the empty database, no script errors |
| Public routes over HTTPS | `/`, `/about/`, `/services/`, `/erp/`, deep links, `/health`, `/api` (401 without a token), WebSocket handshake |

**Not run:** the other click-throughs (`chat`, `events`, `media`, `public-live-e2e.mjs`; their paths were fixed
but they were not executed); Let's Encrypt renewal was not re-tested; no load testing; the backend suite was not
rerun after the last frontend-only fixes (they did not touch the backend).

## What is NOT done

| | |
|---|---|
| **Backups** | **Manual only** (a dump before each deploy, see above). Still missing: nightly `pg_dump` plus `/srv/oscenia/uploads`, copied off the box, with a restore rehearsal. Do this before real data goes in |
| **AI meeting minutes** | Off until `AI_API_KEY` is set in `/srv/oscenia/api.env` (owner will provide it later) |
| **Old server checkout** | Done: `main` has the new layout. So the old checkout `/var/www/oscenia-web` on the server (at the old `eab6848`) must **never be pulled**: it has no `package.json` at its root any more and its update routine would fail. Production is not deployed from GitHub; it is shipped with `deploy/vps/ship-static.sh` and `update-api.sh` |
| **SSH access** | By root password, which was shared in chat (again on 14 and 18 Dec for the four deploys). SSH keys with a non-root deploy user, and a rotated password, are still advised (the owner chose to defer) |
| **CEO in the workspace/chat** | The CEO has no workspace role, so Team Chat answers 403 ("not in the workspace yet"). Add one if the CEO should use chat and tasks |
| **Users** | Only the CEO exists. Create the team from the Users screen |
| **Sending** | Only the website's Start Your Event form sends email (SMTP, to three staff addresses). WhatsApp, ERP email and push are not built. Invitations, reminders, greetings and campaigns record intent and send nothing |
| **Website mail secret** | The Gmail app password for the inquiry email was shared in chat on 10 Dec 2026: rotate it, then update the four `SMTP_` lines in `/srv/oscenia/api.env` and restart `oscenia-api` |
| **Reminders and broadcasts** | 8 of 48 event actions are not on the server (add/update/remove/send reminder, send/cancel/retry broadcast) |
| **Other unwired** | Logging an unplanned cost (budgets have no screen), some MoU template editing actions, Google Calendar sign-in, live calls (audio/video/screen share) |
| **Monitoring** | Only `/health`. No uptime alerts, log shipping or error tracking |
| **Docs** | The dated client-feedback records still use the old paths on purpose; each has a note at the top |

## Neighbour: the `fyers_v2` trading bot (2026-10-19)

The VPS also runs the owner's live trading bot. It must never be interrupted by Oscenia work (no server work 09:00 to 15:45 IST on
weekdays). On 19 Oct its option exit orders were **rejected by the broker because they left from the server's IPv6 address, while the
Fyers whitelist holds the IPv4 `194.164.148.203`**. Fixed the same day with an IPv4 preference in `/etc/gai.conf` (verified; undo and
details in `deploy/vps/README.md`, "Changes made on the server outside Oscenia"). The bot is **still stopped** and starting it is the
owner's decision. Still to do by the owner: confirm the whitelist, check the Fyers positions and P&L for the failed 13:20 exits.
Not Oscenia's doing: the server was rebooted on 17 Oct by someone else, which exposed several other broken services (`sessions`, `tele_signals`,
`cryptopanic_project`, `wg-quick@wg0`) and the owner has since stopped `abhi-tele` (a 1.3 GB memory hog).

## Decisions still open

1. **Warehouse (and every business role) can still read the whole journal**, projects and vendors. The dashboard
   and project figures are computed in the browser from the full ledger. Tightening it needs role-scoped
   server summaries. Product decision.
2. **A PM may read the financial statements.** An existing test says so ("a PM oversees the budget"); kept.
3. **A 403 on a collection now means "empty for this role"**, not an error.
4. **Accounting questions for the client** (from `docs/finance-backend/07-open-questions.md`): is Oscenia a PKP
   (VAT on)? defer down-payment revenue? one legal entity or three? SGD for Singapore? migrate existing books?
   Per-document tax mode on the PDFs, and partial warehouse checkout, are still waiting.

## Risks to keep in mind

- **Shared server, one core, 3.8 GB RAM.** The API is capped (700 MB), runs at low priority and is the first
  thing the kernel will kill; swap is 2 GB. Still, a runaway process there can hurt neighbours, and vice versa.
- **No backups** (above). The database is the only copy of the data.
- **Secrets** live only in `/srv/oscenia/api.env` (mode 600) and as password hashes in the database. Nothing
  sensitive is in git. The CEO's password was chosen by the owner; it is long enough but guessable, so change it
  after the first login (top-right menu → Change password).
- **Windows build trap:** building from Git Bash rewrites values like `/api/v1`. Use `deploy/vps/ship-static.sh`,
  which guards against it.

## For a new session (or a new person)

1. Run `bash deploy/vps/smoke-test.sh`: ten public checks, no credentials, tells you in seconds whether production is up.
2. Read this file, then `deploy/vps/README.md`.
3. Server access is `deploy/vps/ssh-run.py` with the root password in the `VPS_PW` environment variable. The password is
   not stored anywhere; ask the owner. Read-only probes are fine; ask before any change (the server is shared).
4. When you finish, update this file, the runbook if production changed, and the Claude memory notes.

## How to update production

- **Website / ERP:** `VPS_HOST=… deploy/vps/ship-static.sh` (builds on your machine, ships a release, atomic switch).
- **Backend:** `VPS_HOST=… deploy/vps/update-api.sh` (ships the committed code, runs migrations on restart).
- **Rollback:** repoint the `site` symlink, restore the Nginx backup in `/root/nginx-backup/`, or swap
  `erp-backend.prev` back. Exact commands are in `deploy/vps/README.md`.

## How to test locally

See the root [`README.md`](../README.md): website `npm run dev`, ERP `npm run dev` (demo mode), ERP against a
local backend, and the Docker stack. Checks: `npm run verify` / `verify:render` in `erp-frontend/`, `pytest` in
`erp-backend/`, and `node scripts/stack-e2e.cjs` / `finance-live-e2e.mjs` for browser runs.
