# Website admin guide (Services portfolio)

Live since 9 Dec 2026 at **https://osceniaevents.com/admin**. It edits the Services page: the grid of
project tiles and each project's case page (`/services/<slug>`). It is **separate from the ERP**:
its own accounts, its own sign-in, nothing shared.

## For the person editing the site

**Signing in.** Open `/admin`, enter your email and password. Five wrong tries lock the account for
15 minutes. Sessions last 8 hours. "Change password" is in the top bar (minimum 12 characters);
changing it signs out every other session.

**The project list.** One row per project, in the order visitors see them.
- Drag a row, or use the arrows, to reorder.
- Hide / Show: a hidden project disappears from the site (its page shows "Not found") but is kept.
- Delete: permanent, asks for confirmation.
- "New project" adds a tile.

**Editing a project.**

| Field | What it does |
|---|---|
| Brand name, event type | Tile title and the subtitle on the hero (event type is one of the six on the Contact form) |
| Logo | The round badge on the hero. PNG or WebP, up to 2 MB |
| Tile image | The picture in the Services grid. JPG, PNG or WebP, up to 15 MB |
| Hero image | Large picture at the top of the case page |
| Intro and story, English **and** Indonesian | Both languages are required for both texts; the site shows the visitor's language |
| Photo strip | Up to 24 pictures in the scrolling strip; add, remove, reorder |

The editor shows a live preview of the tile and the case page. Leaving with unsaved changes asks
first. The address (slug) is fixed when a project is created and cannot be changed later.

**When it shows up.** Within about 20 seconds of saving (browsers cache the public data briefly).

**Client names.** Per the site rules, keep "Brand A–F" style placeholders until the client confirms
real names and logos.

## For the developer / operator

**Parts**
- Backend `erp-backend/app/domain/site/` (`models.py`, `auth.py`, `router.py`, `cli.py`); migration
  `x2a5c7e9f041_site_admin_portfolio.py` creates `site_admins`, `portfolio_projects`,
  `portfolio_images` and seeds the six starting projects.
- Frontend `website/src/pages/admin/` (lazy-loaded; `/admin` renders without the intro or layout) and
  `website/src/data/portfolio.js`. Services pages read the API and fall back to the static list in
  `src/data/site.js` if the API is unreachable.
- Tests: `erp-backend/tests/test_site_admin.py`.

**API**
- Public: `GET /api/v1/site/portfolio`, `/site/portfolio/{slug}` (published only, cached 20 s),
  `/site/media/{key}` (serves only files that a project references).
- Admin, under `/api/v1/site-admin`: `login`, `logout`, `me`, `password`, `projects` (CRUD),
  `projects/{id}/visibility`, `projects/reorder`, `uploads/{logo|image}`.

**Security design.** Separate JWT (audience `oscenia-site-admin`) in an HttpOnly, SameSite=Strict
cookie scoped to `/api/v1/site-admin`; ERP tokens do not work here and vice versa. Writes need the
`X-Site-Admin` header. Login is throttled per account and per IP. Uploads are checked by content
(not file name) and re-encoded; SVG is refused. Every change is written to the audit log as
"site admin <email>". Uploaded files are protected from the storage sweep.

**Managing admin accounts** (on the server, as the `oscenia` user with `/srv/oscenia/api.env`;
the password is read from stdin or a prompt, never from the command line):

```
python -m app.domain.site.cli create-admin EMAIL "Full name"
python -m app.domain.site.cli set-password EMAIL
python -m app.domain.site.cli disable EMAIL
```

Example (from `/srv/oscenia/erp-backend`):
`systemd-run --pipe --wait --quiet -p User=oscenia -p WorkingDirectory=/srv/oscenia/erp-backend -p EnvironmentFile=/srv/oscenia/api.env /srv/oscenia/venv/bin/python -m app.domain.site.cli set-password EMAIL`

**Deploying.** Backend as for the ERP (the migration runs when the API starts). The website bundle
goes in the release folder root next to `erp/`: copy the current release, unpack the website `dist`
over everything except `erp/`, then repoint the `site` symlink. nginx needs no change: `/admin`
falls through to `index.html` and the app handles it.

**Known limits.** Images are not cropped on upload (CSS crops them). No nginx-level rate limit on
the login (the app-level lockout applies). Slugs can't be renamed.
