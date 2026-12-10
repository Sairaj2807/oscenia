# Changelog (production deploys)

One entry per change that reached https://osceniaevents.com. Newest first. Add an entry whenever you deploy.
Backups are in `/srv/oscenia/backups/` on the server; `Alembic` is the database head after the deploy.

## 10 Dec 2026: Website changes from the client's PDF
- Home: the four event categories (renamed, clickable, each opens `/categories/<category>`; every Services
  event is listed under its category on Home); client logo strip and testimonials editable in `/admin`.
- Services: "Scroll to continue" prompt; tile videos play on hover; case page has a play button with
  controls, and a photo-only grid with a larger-view lightbox. Admin edits logo, name, category, video, photos.
- Start Your Event: new email, Instagram, TikTok, address, four event types; the form now posts to
  `/api/v1/site/inquiry` (saved, then emailed to three addresses over SMTP). Footer text updated.
- Alembic `y3b6d8f0a152` (event_type remapped to four categories: Brand Experience stays 1, everything else
  becomes 0; `video_key`; `client_logos`, `testimonials`, `site_inquiries`). Needs `SMTP_*` in `/srv/oscenia/api.env`.
- Backup `pre-pdf-website-changes-20261210-230132`; previous backend `/srv/oscenia/erp-backend.prev`; website
  release `20261210-230301` (previous `20261209-104225`, the rollback target; ERP folder carried over unchanged).
  SMTP settings added to `/srv/oscenia/api.env`; one test mail sent to the sender account only (not through
  the live form, which would have mailed the client's staff).
- Shipped at 23:01 IST, outside the freeze window. `fyers_v2` not touched. Branch `feature/pdf-website-changes`.
  Guide: `docs/Website-Admin-Guide.md`.

## 9 Dec 2026: Website admin
- New `/admin`: edit the Services portfolio (tiles and case pages, English and Indonesian text, images,
  order, hide, delete). Separate sign-in from the ERP. First admin created on the server by CLI.
- Alembic `x2a5c7e9f041` (creates `site_admins`, `portfolio_projects`, `portfolio_images`, seeds Brand A to F).
- Backup `pre-site-admin-20261209-104110`; previous backend `/srv/oscenia/erp-backend.prev`; website release
  `20261209-104225` (previous `20261208-111833`).
- Shipped inside the weekday freeze on the owner's explicit override. `fyers_v2` not touched.
- Guide: `docs/Website-Admin-Guide.md`.

## 8 Dec 2026: Roles regrouped, and a login outage fixed
- Six roles (see `docs/Roles-and-Permissions.md`). Alembic `w1f4b6d8e930`. Backup `pre-role-rename-*`.
  ERP release `20261208-104403`; owner's freeze override.
- **Outage:** that ERP build had been made without `VITE_API_URL=/api/v1`, so it called
  `http://localhost:8000` and every login showed "Cannot reach the server". Rebuilt with the variable and
  redeployed (release `20261208-111833`). Lesson: always build through `deploy/vps/ship-static.sh` or set the
  variable; check the bundle does not contain `localhost:8000`.

## 7 Dec 2026: CEO-editable role permissions
- Role permissions screen, `role_module_access` table. Alembic `v9e3a5c7d829`. Backup
  `pre-role-permissions-*`; ERP release `20261207-123635`; owner's freeze override.

## 21 Oct 2026
- `main` on GitHub became the monorepo (fast-forward of `feature/erp-integration`).

## 17 Oct 2026: First production go-live
- Website, ERP and API on one domain on the shared VPS. See `docs/GO-LIVE-STATUS.md`.
