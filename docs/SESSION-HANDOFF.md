# Session handoff

> **Start here (updated 29 Dec 2026).** A new session has no memory of earlier ones; this page and the files it
> points to are the memory. Read in this order: this page, [GO-LIVE-STATUS](./GO-LIVE-STATUS.md) (what is live
> and open), [DEPLOY-RUNBOOK](./DEPLOY-RUNBOOK.md) (how to ship and roll back), then the feature page you need.

## What this is
Oscenia: an events company. One monorepo holds the marketing website (`website/`), the ERP (`erp-frontend/`,
`erp-backend/`) and the VPS deployment (`deploy/vps/`). Live at https://osceniaevents.com on a **shared** VPS
(194.164.148.203) that also runs a live trading bot (`fyers_v2`). The owner, Sairaj Bangar (CEO), directs the work
in chat and shares server credentials per task.

## Where the working copy is
The full git clone with all the December work was at `C:\Oscenia-monorepo`; on the machine used on 10 Dec 2026 it is
`C:\Users\grain\Desktop\Graindigits_master\Master\Oscenia-monorepo`. (Check which one exists; the folder holding the client
documents is the older workspace, `...\Master\Oscenia-website-and-ERP-main`.) The older folders under
`C:\Oscenia-website-and-ERP-main` (`oscenia-web/`, `erp-prototype/`) are the pre-monorepo layout and are stale;
do not deploy from them. A `.git` at that workspace root must not be committed or pushed from.

## Branch and GitHub state (updated 29 Dec 2026)
- GitHub `Sairaj2807/oscenia` `main` **matches production** (code `84e798f` at the 29 Dec deploy, plus docs commits
  after it; `feature/document-branding` is merged and can be deleted). On 14 Dec the December chain (`feature/role-permissions` > `feature/role-rename` > `feature/site-admin`
  > `feature/pdf-website-changes`) was fast-forwarded into `main` and pushed; the earlier HTTP 403 on push is gone
  for the account on that machine. Every deploy since was merged to `main` and pushed the same day.
- The working clone on the 14-18 Dec machine is `D:\Transfer\other\Oscenia-monorepo`. New work: a short-lived branch off
  `main`, merged and pushed when the owner says so; never force-push.
- That machine has no Node and no Git on `PATH`. Git is at `C:\Program Files\Git\cmd\git.exe` and needs
  `-c safe.directory=D:/Transfer/other/Oscenia-monorepo` (the drive does not record ownership) and, with no global
  identity, `-c user.name=... -c user.email=...` per commit (earlier commits use the author `Sairaj`). Node was run from a
  portable zip (nodejs.org) unpacked outside the repo; `npm ci` in `erp-frontend/` takes about 25 minutes on that connection.
- Deploying from PowerShell: do not pass a multi-line script to `ssh-run.py` as one argument (it is split into
  separate commands). Upload it with `--put` and run `bash /root/script.sh`; see the 14 Dec entry in the changelog.

## Features shipped in Dec 2026 (details in the linked docs)
| Date | What | Doc |
|---|---|---|
| 7 Dec | CEO can choose which screens each role sees | [Roles-and-Permissions](./Roles-and-Permissions.md) |
| 8 Dec | Six roles; Warehouse merged into Operation & Finance; Experience Design & Editing added | same |
| 9 Dec | Website admin `/admin` for the Services portfolio | [Website-Admin-Guide](./Website-Admin-Guide.md) |
| 10 Dec | The client's website PDF: four event categories (Home cards link to `/categories/<slug>`), editable client logos and testimonials, event videos, photo lightbox, scroll prompt, new contact details, and the inquiry form that now saves and emails to three addresses | same, and [CHANGELOG](./CHANGELOG.md) |
| 14 Dec | Portfolio logos bigger, no gold disc; site music pauses during videos (website) | [CHANGELOG](./CHANGELOG.md) |
| 14 Dec | Camera QR scanner on Events > Check-in (ERP) | same |
| 18 Dec | Seamless client-logo marquee; Services tiles and case hero fit phones and tablets (website) | same |
| 28 Dec | Quotation client is picked from a list (ERP) | same, and [Quotation-Guide](./Quotation-Guide.md) |
| 30 Dec | Issued documents keep their look; client signature block with Name/Title/Date; CEO in Team Chat with a company #general; Add project by hand; "Oscenia Workspace" name (ERP + backend, migrations `a5d8f0b2c374`, `b6e9a1c3d485`) | [CHANGELOG](./CHANGELOG.md), [Document-Look](./Document-Look.md) |
| 29 Dec | Document look: logo, colours, bank box, contacts, signatures on invoices and quotations; quotation line details and quantity (ERP + backend, migration `z4c7e9a1b263`) | [Document-Look](./Document-Look.md), [CHANGELOG](./CHANGELOG.md) |
Also written: [Project-Workflow](./Project-Workflow.md) (how a project moves through the ERP) and
[Quotation-Guide](./Quotation-Guide.md) (creating and sending a quotation, step by step).
PDFs of the guides are generated from these markdown files with `docs/build-pdfs.py`. The client-facing Quotation
guide PDF (with screenshots) is different: it was made from hand-written HTML printed by headless Edge, with
sample-data screenshots from an offline demo build (`VITE_DEMO_MODE=on`), and is kept outside git. Rebuild it when the
quotation screens or the Document look change. [Document-Look](./Document-Look.md) is the page for the 29 Dec feature.

## Habits the owner expects
- "Answer in chat" means plan or explain in chat, do not build yet; "go ahead" approves the plan given.
- Ask before server changes; one decision at a time. Weekday 09:00-15:45 IST is a freeze, overridable only by
  the owner for a named deploy.
- Client names stay as placeholders (Brand A-F). Respect `prefers-reduced-motion`.
- Never put a password, key or secret in a file; remind the owner to rotate credentials they paste in chat.
- Report truthfully: if a test fails or a step was skipped, say so.

## Gotchas learned the hard way
- ERP built without `VITE_API_URL=/api/v1` calls localhost and nobody can log in (8 Dec outage). See runbook.
- Backend tests need Docker Postgres on port 5433; a stale second pytest run on the same DB causes flaky
  failures; one workspace test (task audit order) is a known flake.
- Port 8000 on the owner's PC is used by another app; use another port for a local API (e.g. 8011).
- The website plays an intro on every fresh load and redirects to `/`; to test another route open `/`, press
  Escape, click the nav link. Public portfolio data is browser-cached for ~20 s.
- A new role needs a Postgres enum migration and updates in both `rbac.py` and `roles.js`.
- The four event categories are an index into one list used in many places (`contact.eventTypes`, `direct.items`,
  `CATEGORIES`, a project's `event_type`, and `EVENT_TYPES` in `site/router.py`). Never reorder them; adding a
  fifth means touching all of those. See `website/docs/content-guide.md`.
- The Start Your Event form only sends email if `SMTP_*` are set in `/srv/oscenia/api.env`; otherwise it still saves
  to `site_inquiries`. Do not test the live form casually: it mails the client's staff. Test the SMTP login with the
  app's own mail code and `INQUIRY_TO` set to your own address (see the runbook).
- Deploying with only the root password (no SSH keys): `deploy/vps/ssh-run.py`, not the scripts that call `ssh`.
  On Windows, `tar` needs `--force-local` for a `C:/...` path.
- Name-matching trap (28 Dec): ERP forms that take a client, vendor or project as typed text and join it to a saved
  row by exact name fail with "has no server key" when the name differs or the row was never saved. The quotation form
  now uses a picker. The PO, procurement and delivery-order forms already used pickers (they send business ids that
  `apiWrites.js` turns into keys), so only the quotation form had this fault. Check any new form for it.
- Testing the ERP form offline: build with `VITE_DEMO_MODE=on` and `VITE_API_URL=http://127.0.0.1:9/api/v1` (a port
  that refuses), serve `dist` under `/erp/` with SPA fallback, click a demo account then Sign in, and navigate with the
  sidebar (a full reload drops the demo session). The test libraries live in the session scratch folder and can vanish:
  `pip install --target <dir> paramiko` and `npm i playwright-core` restore them.
- Client-facing PDF guides are made outside git (this repo never holds PDFs from the client folder); `docs/build-pdfs.py`
  covers the older guides.

---

# Older history: ERP phases P0 to P9 (written 14 Oct 2026, kept for reference)

> **Update, 17 Oct 2026.** This repository is now one monorepo deployed on one VPS (`https://osceniaevents.com`). Read [GO-LIVE-STATUS](./GO-LIVE-STATUS.md) first, then [deploy/vps/README](../deploy/vps/README.md). Path changes: `erp-frontend/` is now `erp-frontend/`, `oscenia-web/` is now `website/`. Deploys are no longer by Vercel CLI. Production has real login only (demo mode is dev and tests only), pages are role-guarded and the API gates reads by module. Where this document disagrees with that, the newer docs win.


Written 14 Oct 2026 so a fresh session can carry on without the old conversation. Read this, then
`C:\Users\rahul\.claude\plans\polymorphic-crunching-dahl.md` (the approved plan) and
`docs/PROJECT-STATUS-BY-BRANCH.md` (what exists on which branch).

## Where things stand

- Repo `E:\Master - slave\RR projects\Oscenia website and ERP`, branch `feature/finance-gaps` (the integration
  branch; everything else is in it). Backend `erp-backend/` (FastAPI, SQLAlchemy async, Alembic, Postgres 16),
  frontend `erp-frontend/` (React/Vite, zustand).
- **All of P0 to P9 are built and committed.** Pushed through P9 part 1 (`8b62caf`). P9 part 2 (campaigns,
  `a63ad34`) is committed and its full-suite run is green; push it if it is not yet on origin
  (`git log origin/feature/finance-gaps..` shows what is unpushed).
- One Alembic head: `u8d2f4b6c718` (check with `alembic heads`).
- **Deliberately left for later (user's call):** event broadcasts and reminder rules persisted on the server
  (nothing fires them; the prototype's `lib/broadcasts.js` is still demo-only).

## What each phase gave (one line each)

P0 search respects the role's modules, rating needs a finished non-cancelled project. P1 CEO user admin,
temporary passwords, one-time reset links, change password, saved language. P2 project edit, crew
edit/deactivate/delete. P3 vendor files, PO delivery status, client history. P4 vendor lifecycle board on the
server. P5 orphaned-file sweep and the dashboard trend. P6 the client's tokenised rating link.
**P7** search finds chat messages, tasks, events and file names (`pg_trgm` GIN indexes; hits carry a `ref`
`channel:<uuid>` / `project:<no>` / `event:<no>`; guests are not searchable).
**P8** stock edit/archive/delete (value and type lock once an item has history; quantity only via movements);
delivery orders take a drawn PNG signature (`SIGNATURE` file kind, `delivery_orders.signature_key`, protected
in `storage_sweep.KEY_COLUMNS`), dispatch needs it unless `company_settings.allow_unsigned_dispatch` (a checkbox on the
Warehouse page for the CEO and Finance; with it on, Dispatch goes straight through and a Sign button remains).
**P9 part 1** CRM relations: contacts (birthday MM-DD), event cycles, anniversary, nudge lead, handled nudges,
greetings marked sent, `/crm/calendar` with prepared `wa.me`/`mailto:` links, daily scan raises reminders
(new `ReminderKind.NUDGE`, enum rebuilt on downgrade). Rules are a Python port of `lib/crm.js`
(`app/domain/crm/rules.py`) tested against `tests/fixtures/crm_relations_matrix.json`, which is generated by
`erp-frontend/scripts/gen-crm-fixture.mjs`.
**P9 part 2** campaigns: merged contact list (`crm/contacts.py`, same fixture), campaigns as records with a
fixed audience snapshot (`crm/campaigns.py`), CSV export (formula-safe), mark reached, unsubscribe, erasure
hook in `events/guests.erase_guest`, action `manage_campaigns` (CEO, Sales). Nothing is sent anywhere.

## Last full run (on the tree of `a63ad34`)

Backend: 11 batches of 7 files, 2,129 tests, every batch exit 0 (270, 236, 179, 603, 100, 140, 193, 72, 136,
113, 87). Frontend: `npm run verify` (293 adapter, 40 event, 47 public-layer), `build`, `verify:render` pass.
Click-through `node scripts/finance-live-e2e.mjs`: **55 of 55 on the tree of `8f20814`** (a clean full run, exit 0).
Earlier runs in this session had failures that were the script's or the machine's, not the app's: a checkbox the
script tried to `check()` (the box follows the server, so click it), and once the Vite server died mid-run, which
made every later step fail with `ERR_CONNECTION_REFUSED`; kill the runner (`taskkill /PID <node> /T /F`) and rerun.

## Not run / open

Real phone (signature pad on touch, WhatsApp links), a hosted server, a large video through a proxy, any real
sending provider. Hosting decision, merge to `main` (order in `docs/PROJECT-STATUS-BY-BRANCH.md`), an audit-log
screen, the client-facing offline demo (`invite-e2e.mjs`) not rerun since the media changes. Not built by design:
real sending, tax PDFs, email forgot-password, live calls, server-side broadcasts. The old free-text client
birthday/anniversary scan still runs beside the structured one, so a client with both can get two reminders.

## Rules the user set (keep following them)

- Terse user. One question at a time. State what was and was not run. Never claim a check passed that was not run.
- Never `ruff format app` repo-wide (format only files you created). `ruff check`, `mypy app`, one Alembic head.
- Commit by explicit file paths, trailer `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
  Do not push before `verify:render` has finished. Do not restart reaped background tasks unless asked.
  Wait for the user's go-ahead before pushing or starting the next phase.

## How to run the gates (and what bit us)

- **Docker Desktop must be running** (container `oscenia-erp-db`, port 5433).
- Backend tests: `cd erp-backend; .venv/Scripts/python -m pytest -q -p no:cacheprovider tests/test_x.py`. The full
  suite is run in batches of 7 files (about 25 minutes); never alongside a click-through; do not edit app code
  between batches.
- Frontend: `cd erp-frontend; npm run verify`, `npm run build`, `npm run verify:render`.
- Click-through: `node scripts/finance-live-e2e.mjs` (own backend :8771, Vite :5283, scratch DB
  `oscenia_fin_e2e`). `ONLY="<regex of step names>"` runs some steps (include "CEO signs in", it fetches the
  token). Kill stale `uvicorn app.main`, Vite and Playwright first. Low free memory (300 to 600 MB) gives
  30-second timeouts that look like code bugs; a step that advances a project to feedback must be last.
- Migration check on a scratch DB: create `oscenia_x_scratch`, `DATABASE_URL=... alembic upgrade head`,
  `alembic check` (expect only the three `ix_*_trgm` indexes as drift: intentional), `downgrade -1`, `upgrade head`,
  drop it.
- Gotchas: Postgres sequences are not rolled back with a test's transaction (assert a number's format, not its
  value); the bash tool collapses `\\n` in heredocs and chokes on some quote patterns (write patch scripts with the
  Write tool, use `chr(92)` for backslashes); many files are CRLF and UTF-8 (read/write with `newline=""` and
  `encoding="utf-8"`, never the default codec); `util.until` in the click-through returns the matching item, not the
  whole payload; Playwright refuses an `aria-disabled` click without `{ force: true }`; same-URL-with-hash does not
  reload (go through `about:blank`); `client` and `client_for` share one HTTP client in tests; an explicit constraint
  name on a model is used verbatim by Alembic's naming convention (name it the full `uq_<table>_<cols>`);
  `server_default=now()` is the transaction start (stamp ordered rows from the application clock);
  per-file ruff `F811` ignores live in `pyproject.toml` for test files that import the `world` fixture.
