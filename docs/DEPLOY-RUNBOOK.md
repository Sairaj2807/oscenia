# Deploy runbook

The step-by-step for shipping a change to https://osceniaevents.com and undoing it. The server's wiring
is in `deploy/vps/README.md`; what is live right now is in `docs/GO-LIVE-STATUS.md`; the history is in
`docs/CHANGELOG.md`. Nothing here contains a secret: the server password is given to you by the owner in
chat, used for the task, and never written to a file.

## Rules before you touch the server
1. **It is a shared server.** `fyers_v2` (a live trading bot) runs there. Never stop, restart or edit it
   or `/root/Fyers_v2`. Reload Nginx (`nginx -t && systemctl reload nginx`), never restart it.
2. **Freeze window:** no server work 09:00 to 15:45 IST on weekdays (trading hours). Only the owner can
   override it, explicitly, for one named deploy (they did on 7, 8 and 9 Dec 2026). Approval for one
   deploy does not carry to the next. Check the time: `date` on your machine converts easily (IST = UTC+5:30).
3. **Ask before any change**; read-only probes are fine.
4. **Never write a password or key into a file or into git.** Pass it as the `VPS_PW` environment variable
   (for `deploy/vps/ssh-run.py`) or use SSH keys if the owner has set them up.
5. **Do not push, merge or force-push** unless the owner asks.

## What is where on the server
- Static files: `/var/www/oscenia/site` is a symlink to `/var/www/oscenia/releases/<timestamp>/`. The release
  folder holds the website at its root (`index.html`, `assets/`, `services/` ...) and the ERP in `erp/`.
  Each deploy makes a new release folder; `ship-static.sh` keeps the last three.
- API: `/srv/oscenia/erp-backend` (previous copy `erp-backend.prev`), service `oscenia-api.service`
  (port 8010, one worker), secrets in `/srv/oscenia/api.env` (mode 600), uploads in `/srv/oscenia/uploads`
  (this includes website-admin images), backups in `/srv/oscenia/backups`.
- Starting the API runs `alembic upgrade head` first; if a migration fails the service does not come up.
  Rolling the code back does **not** undo a migration, so keep migrations compatible with the release before.

## Checklist for any deploy
1. **Tests green locally.** Backend: Docker Postgres on port 5433, then from `erp-backend/`:
   `ruff check .`, `pytest -q` (the full suite takes about 17 minutes; run the files you touched plus
   `tests/test_access_policy.py`, `tests/test_storage_sweep.py`, `tests/test_auth_rbac.py` at minimum).
   Website, from `website/`: `npx oxlint src` and `npx vite build`. ERP, from `erp-frontend/`: `npm run verify`
   and a build.
2. **Server state matches what you expect.** Alembic head on the server should equal the previous head of
   your branch (e.g. before the website admin it was `w1f4b6d8e930`). Command:
   `systemd-run --pipe --wait --quiet -p User=oscenia -p WorkingDirectory=/srv/oscenia/erp-backend -p EnvironmentFile=/srv/oscenia/api.env /srv/oscenia/venv/bin/alembic current`
3. **Backup the database** if the deploy has a migration (or always, it is cheap):
   `VPS_HOST=root@194.164.148.203 deploy/vps/backup-db.sh before-<feature>`
4. **Backend:** `VPS_HOST=root@194.164.148.203 deploy/vps/update-api.sh` (packs the *committed* HEAD, so
   commit first). It swaps the code, installs, restarts and waits for `/health`.
5. **Static files (website + ERP together):** `VPS_HOST=root@194.164.148.203 deploy/vps/ship-static.sh`.
   It builds both on your machine (never on the server: one core, no spare RAM) and shuts out the known
   build trap below.
   - **Website only** (when you want the ERP exactly as it is): copy the current release, replace
     everything except `erp/` with `website/dist`, relink. This is what was done on 9 Dec 2026.
   - **ERP only:** copy the current release, replace `erp/`, relink.
6. **Nginx** only changes when routes change (`deploy/vps/nginx-osceniaevents.conf` is the repo copy of
   `/etc/nginx/sites-enabled/osceniaevents`). `/admin` needed no Nginx change: it falls to `index.html`.
7. **Verify live** (see below), then add an entry to `docs/CHANGELOG.md` and update `docs/GO-LIVE-STATUS.md`.

## Deploying with only the root password (no SSH keys)
`update-api.sh`, `ship-static.sh` and `backup-db.sh` call plain `ssh`, which needs a key. With only the password, do
the same steps through `deploy/vps/ssh-run.py` (needs `pip install paramiko`; password only in `VPS_PW`, with
`MSYS_NO_PATHCONV=1` in Git Bash). **From PowerShell, do not pass a multi-line script as one argument**: it is split
into separate commands and runs as garbage on the server (this happened on 14 Dec 2026; checked afterwards, no harm).
Write the script to a file, `--put` it to `/root/`, and run `ssh-run.py "bash /root/script.sh"`; delete the uploads
afterwards. The 14 and 18 Dec releases (website-only, and ERP-only: copy the current release, replace the root
`index.html` and `assets/`, or `erp/index.html` and `erp/assets/`, relink) went out that way. The 10 Dec 2026 release:
1. Backup: run the body of `backup-db.sh` as one `ssh-run.py "bash -s <<'EOS' ... EOS"` command.
2. Backend: `git archive --format=tar.gz HEAD erp-backend > erp-backend.tgz`; `ssh-run.py --put` it to `/root/`; then
   run the `REMOTE` block of `update-api.sh`. If the release adds settings (e.g. `SMTP_*`), append them to
   `/srv/oscenia/api.env` first, **before** the restart, and keep it mode 600.
   The 29 Dec 2026 release (backend + ERP, with a migration) went out this way: probe (`alembic current`, live
   release, `systemctl is-active`), backup, `git archive` of HEAD, `--put` the tarball and a script holding the
   `REMOTE` block, run it, confirm `alembic current` shows the new head, then an ERP-only static release. On
   Windows, plain `tar -czf` is right for the static tarball (`--force-local` is GNU-only and fails there); if a
   shipping script stops part-way it may leave an unlinked copy in `/var/www/oscenia/releases/`: remove it.
   **Never prune old releases with `ls -1dt ... | tail -n +N`** (30 Dec 2026, one minute of HTTP 500): `cp -a` keeps
   the source folder's old modification time, so a new release can sort as the oldest and be deleted while `site` points
   at it. Sort by name and exclude `readlink -f /var/www/oscenia/site`: `ls -1d releases/* | sort | head -n -5 | grep -vxF "$LIVE"`.
   `ship-static.sh` still has the old `ls -1dt` line; fix it before using that script.
3. Website only: `npx vite build` in `website/`; pack **only `index.html` and `assets/`** if `public/` did not change
   (`tar --force-local -czf x.tgz index.html assets`, run from `dist/`; the full `dist` is ~130 MB of video);
   upload; on the server `cp -a` the current release to a new timestamped folder, delete its `assets/` and
   `index.html`, unpack over it, check `index.html`, `assets/` and `erp/` exist, then repoint the `site` symlink.
4. Verify with `deploy/vps/smoke-test.sh` and a browser pass, then delete the uploaded tarballs from `/root/`.
5. **Testing outgoing mail without mailing anyone:** on the server run the app's own `mail.send_inquiry` through
   `systemd-run ... -p EnvironmentFile=/srv/oscenia/api.env -p Environment=INQUIRY_TO=<your own address>`. Do not submit the live
   form to test it: it mails the real recipients.

## The build trap (caused the 8 Dec 2026 outage)
The ERP must be built with `VITE_API_URL=/api/v1`. Without it the bundle calls `http://localhost:8000` and
every login shows "Cannot reach the server". In Git Bash on Windows the value `/api/v1` is also silently
rewritten to `C:/Program Files/Git/api/v1` unless `MSYS_NO_PATHCONV=1` is set. `ship-static.sh` handles both
and refuses a bad bundle. If you build by hand, check: `grep -rl "localhost:8000" dist` must find nothing.
The website bundle uses a relative `/api/v1` by default and needs no variable.

## Verify live (no credentials needed unless noted)
- `bash deploy/vps/smoke-test.sh`: ten public checks.
- `curl https://osceniaevents.com/health` returns `{"status":"ok","database":"ok",...}`.
- `curl https://osceniaevents.com/api/v1/site/portfolio` lists the projects.
- `/`, `/services`, `/admin` (login form), `/erp/` load; a browser login to the ERP and to `/admin` work
  (a real browser: Playwright is in `erp-frontend/node_modules`; the site plays an intro first, press Escape).
- On the server: `systemctl is-active oscenia-api nginx fyers_v2`; `fyers_v2` must still be running.

## Rollback
- **Website/ERP files** (instant, no downtime): note the previous release before you switch (the scripts print
  it), then
  `ln -sfn /var/www/oscenia/releases/<previous> /var/www/oscenia/site.new && mv -Tf /var/www/oscenia/site.new /var/www/oscenia/site`
- **Backend code:** `cd /srv/oscenia && mv erp-backend erp-backend.bad && mv erp-backend.prev erp-backend`,
  `systemctl restart oscenia-api`. Remember the database keeps the migration; the old code must tolerate the
  new tables/columns (additive migrations do).
- **Database:** restore only as a last resort and only with the owner's agreement, because it loses
  everything entered since the backup: `zcat <backup>.sql.gz | runuser -u postgres -- psql <db>` into an
  empty database (rehearse on a scratch database first).

## Managing website-admin accounts on the server
See `docs/Website-Admin-Guide.md` ("Managing admin accounts").
