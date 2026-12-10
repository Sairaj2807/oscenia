# Oscenia — workspace rules

Read this before any git, build or deploy action.

**New session? Read, in order:** `docs/SESSION-HANDOFF.md` (the map and the gotchas), `docs/GO-LIVE-STATUS.md`
(what is live), `docs/DEPLOY-RUNBOOK.md` (ship and roll back). Feature guides: `docs/Roles-and-Permissions.md`,
`docs/Website-Admin-Guide.md`, `docs/Project-Workflow.md`. History of deploys: `docs/CHANGELOG.md`.

## What this repo is

One repo holds everything Oscenia ships: the marketing website, the ERP (frontend and
backend) and the VPS deployment. The repo root is this folder (`Oscenia-website-main/`).

- **GitHub:** https://github.com/Sairaj2807/oscenia, branch `main`.
- **Live at `https://osceniaevents.com`** on a **shared** VPS (it also runs trading and other production
  services: never stop, restart or reboot anything there; reload Nginx, never restart it). The website is
  served at `/`, the ERP at `/erp/` and the API at `/api/*`. Nginx serves the static builds and proxies
  `/api` to the API, a localhost-only systemd service with a local PostgreSQL 16. **No Docker, no Caddy, no
  Vercel in production.** Runbook: `deploy/vps/README.md`. Current state and open items: `docs/GO-LIVE-STATUS.md`.
- **Login is real.** A production build has no demo accounts, no offline mode and no role
  switcher. Users are created on the server (`deploy/README.md`, "First deploy only").

## Layout

| Path | What it is | In git? |
|---|---|---|
| `website/` | Marketing site: React 19 + Vite + Tailwind 3. Pages in `src/pages`, components in `src/components`, copy in `src/i18n/dict.js` (EN/ID), data in `src/data/site.js`, served assets in `public/`. Services events, client logos and testimonials are edited in `/admin` and read from the API; the four event categories drive Home, `/categories/<slug>` and the forms | Yes |
| `website/brand-assets/` | Delivered brand pack and designer files. Source material, not served. `brand-assets/README.md` maps every file in `public/` back to its source | No (ignored) |
| `erp-frontend/` | ERP single-page app: React 19 + Vite + zustand. Built with `base: '/erp/'` | Yes |
| `erp-backend/` | ERP API: FastAPI, async SQLAlchemy, Alembic, PostgreSQL 16 | Yes |
| `deploy/vps/` | **Production**: systemd unit, Nginx site, `ship-static.sh`, `update-api.sh`, runbook | Yes |
| `deploy/` (rest) | Docker Compose + Caddy stack, built and run locally; for rehearsal or a future dedicated server. It cannot run on the shared VPS | Yes |
| `docs/` | ERP product and engineering docs. `docs/finance-backend/STATUS.md` is the backend's source of truth | Yes |
| `.github/workflows/ci.yml` | Backend, frontend, website and edge-image checks | Yes |
| Client documents, decks, videos, zips at this level | Source material kept on disk, never committed (see `.gitignore`) | No |
| `_stale-root-git-backup/`, `_stale-erp-prototype-backup/` | Backups of what the restructure replaced. Safe to delete once nobody needs them | No |

Nothing built is committed. `deploy/vps/ship-static.sh` builds the website and the ERP on your machine
and ships them as a release. On Windows Git Bash always build through that script: Git Bash silently
rewrites values like `VITE_API_URL=/api/v1` into `C:/Program Files/Git/api/v1`.

## Standing rules (also in Claude's memory and in the parent folder's CLAUDE.md)

- **Start with `docs/GO-LIVE-STATUS.md`.** It is the master record of what is live, verified and left. Update it, and the
  Claude memory notes, whenever something changes.
- **Never write a password, key or secret into any file.** The owner pastes credentials in chat; use them for the task only.
  In a new session, ask for server access again.
- **Never push, force-push or merge** unless asked. As of 2026-10-21 `main` holds the whole monorepo (the work of branch
  `feature/erp-integration` was fast-forwarded into it); new work goes on a short-lived branch off `main`.
- **`fyers_v2` is a live trading bot on the same server: never interrupt it.** No Oscenia server work 09:00-15:45 IST on weekdays; never stop,
  restart or edit it or `/root/Fyers_v2`; starting it again is the owner's call. Its orders go out over IPv4 (`194.164.148.203`, the whitelisted
  address) thanks to a line in `/etc/gai.conf`; do not undo that. Details: `deploy/vps/README.md` and `docs/GO-LIVE-STATUS.md`.
- **Backups are manual only** (`deploy/vps/backup-db.sh` before each deploy); nothing is scheduled, and the production database holds the only live copy of the data.
- Short chat answers when the owner says "answer in chat"; approvals come one numbered decision at a time.

## Session protocol (so nothing is lost between sessions)

**Start.** A SessionStart hook prints the live repo state (branch, unpushed commits, last commits, the status excerpt)
automatically. Then, without credentials: `bash deploy/vps/smoke-test.sh` confirms production is up. Read
`docs/GO-LIVE-STATUS.md` before acting.

**Tools in `deploy/vps/`:** `smoke-test.sh` (public production check), `ssh-run.py` (run commands or upload over SSH;
password only from the `VPS_PW` env var, ask the owner for it), `ship-static.sh` (build and ship website + ERP),
`update-api.sh` (ship the backend), `session-context.sh` (the hook's output), plus the runbook `README.md`.

**Finish.** Before ending any session that changed something: update `docs/GO-LIVE-STATUS.md` (what is live, done,
left), the matching section of `deploy/vps/README.md` if production changed, and Claude's memory notes
(`oscenia-open-items`, `oscenia-production-vps`, `oscenia-repo-structure`). Commit the docs with the change.

## Git

- Work on a branch, open a PR into `main`. Never force-push.
- Before every push: `git fetch origin` and check `git log HEAD..origin/main`; if GitHub has
  commits that aren't local, integrate them.
- Run the checks for what you touched (below) and say which ones you ran.
- Group changes into logical commits with plain, descriptive messages.
- Before committing, check `git status` for changes made outside the current session. Tell the
  user what they are and commit them under their own message.
- Things that never go to GitHub: `website/brand-assets/`, client documents, `.env` files,
  anything under `deploy/` named `.env.production` / `.env.staging`, and any password. Secrets live only on
  the server in `/srv/oscenia/api.env`.

## Working on the website

- Commands, from `website/`: `npm run dev`, `npx vite build`, `npx oxlint src`,
  `npx vite preview --port 4317 --strictPort`.
- Every fresh page load plays the intro and then redirects to `/`. To test another page, open
  `/`, press Escape (repeat until the intro is gone), then click the nav link.
- The Start Your Event form mails the client's staff on the live site: never submit it there to test. Mail settings
  (`SMTP_*`) live only in `/srv/oscenia/api.env`.
- Videos are encoded for quality: H.264 CRF 18, full source resolution and length. Exception:
  `public/about/fabric-blue.mp4` uses a keyframe every 10 frames so the About hero can scrub it
  backward. Re-encoding is documented in `brand-assets/README.md`.
- Client names and logos are placeholders ("Brand A–F", empty client strip) until the client
  confirms them; the real ones are entered in `/admin`, not in code. Don't add real brand names.
- Respect `prefers-reduced-motion` in every animation, as the existing code does.

## Working on the ERP

- Frontend, from `erp-frontend/`: `npm run dev` (port 5273, demo mode on), `npm run verify`,
  `npm run verify:render`, `npx vite build`.
- Demo mode (offline sign-in, demo accounts, role switcher) exists only under `vite dev` and the
  verify suites. `import.meta.env.PROD` turns it off in every built bundle; `VITE_DEMO_MODE=on`
  opts a deliberate demo build back in. Never set it for the VPS.
- Backend, from `erp-backend/`: needs Docker Postgres on port 5433
  (`docker compose up -d db`). `ruff check .`, `mypy app`, `pytest -q`. Never `ruff format`
  repo-wide. One Alembic head (`alembic heads`).
- Money is a string end to end. Never parse it to a float.
- Start with `docs/Developer-Handover.md` and `docs/SESSION-HANDOFF.md`.
