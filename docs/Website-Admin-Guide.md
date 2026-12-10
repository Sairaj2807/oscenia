# Website admin guide (Services, logos, testimonials)

Live since 9 Dec 2026 at **https://osceniaevents.com/admin**. It edits the Services page: the grid of
project tiles and each project's case page (`/services/<slug>`), the **client logo strip** and the
**testimonials** on the Home page. It is **separate from the ERP**: its own accounts, its own sign-in,
nothing shared.

**Event categories.** A project's "event type" is one of the four categories: Event Management &
Production, Brand Activation & Experiences, Creative & Content Production, Talent & Entertainment. The
Home page lists each project under its category and every category has its own page
(`/categories/<category>`, the Services layout filtered to that category). Change a project's category,
hide it or add one here and Home and the category pages follow within about 20 seconds.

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
| Brand name, event type | Tile title and the subtitle on the hero. The event type is the project's category (one of the four above, the same four as on the Contact form) |
| Logo | The round badge on the hero. PNG or WebP, up to 2 MB |
| Tile image | The picture in the Services grid. JPG, PNG or WebP, up to 15 MB |
| Hero image | Large picture at the top of the case page |
| Intro and story, English **and** Indonesian | Both languages are required for both texts; the site shows the visitor's language |
| Video | Optional. H.264 MP4 or WebM, up to 100 MB (a 10-20 MB clip loads fastest). It plays silently when a visitor hovers over the tile, and with play, pause and volume controls when they open the case page and press play |
| Photos | Up to 24 pictures, **photos only**. They show as a grid under the write-up; a visitor clicks one to see it larger. Add, remove, reorder |

The editor shows a live preview of the tile and the case page. Leaving with unsaved changes asks
first. The address (slug) is fixed when a project is created and cannot be changed later.

**Client logos tab.** The strip of logos across the Home page: add a company name and a PNG
(transparent background; up to 2 MB, resized to 600 px), reorder, hide or delete. With no logos the strip
shows empty slots.

**Testimonials tab.** The quotes that rotate on the Home page: the quote in English, optionally in
Indonesian (the Indonesian site shows the English text if empty), and the company name. Reorder, hide or
delete. If every testimonial is hidden or deleted, the section disappears from the page.

**When it shows up.** Within about 20 seconds of saving (browsers cache the public data briefly).

**Client names.** Per the site rules, keep "Brand A–F" style placeholders until the client confirms
real names and logos.

## For the developer / operator

**Parts**
- Backend `erp-backend/app/domain/site/` (`models.py`, `auth.py`, `router.py`, `mail.py`, `cli.py`); migration
  `x2a5c7e9f041_site_admin_portfolio.py` creates `site_admins`, `portfolio_projects`,
  `portfolio_images` and seeds the six starting projects; `y3b6d8f0a152_site_categories_logos_testimonials_inquiries.py`
  moves projects to the four categories and adds `video_key`, `client_logos`, `testimonials` and `site_inquiries`.
- Frontend `website/src/pages/admin/` (lazy-loaded; `/admin` renders without the intro or layout; `SiteContent.jsx` is
  the logos and testimonials tabs, `VideoField.jsx` the video upload) and `website/src/data/portfolio.js`
  (`usePortfolio`, `useLogos`, `useTestimonials`). Services pages read the API and fall back to the static list in
  `src/data/site.js` if the API is unreachable.
- Tests: `erp-backend/tests/test_site_admin.py`, `erp-backend/tests/test_site_content.py`.

**API**
- Public: `GET /api/v1/site/portfolio`, `/site/portfolio/{slug}` (published only, cached 20 s),
  `/site/logos`, `/site/testimonials`, `/site/media/{key}` (serves only files that a project, logo or video
  references) and `POST /site/inquiry` (the Start Your Event form, see below).
- Admin, under `/api/v1/site-admin`: `login`, `logout`, `me`, `password`, `projects` (CRUD),
  `projects/{id}/visibility`, `projects/reorder`, `logos` and `testimonials` (CRUD + `reorder`),
  `uploads/{logo|image|video}`.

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

**Start Your Event form.** `POST /api/v1/site/inquiry` saves every form in `site_inquiries`, then emails it
to `INQUIRY_TO` (default `official@`, `marissa@` and `evelyne@osceniaevents.com`) with Reply-To set to the
visitor. Mail is sent over SMTP using `SMTP_HOST`, `SMTP_PORT` (587 STARTTLS, or 465 SSL), `SMTP_USER` and
`SMTP_PASSWORD` in `/srv/oscenia/api.env`; with no host set the form is still saved, just not emailed. If
the email fails, the visitor still sees success and the form is kept (`emailed = false`). Five forms an hour
per caller, plus a hidden honeypot field. Read saved inquiries with
`select created_at, name, email, event_type, emailed from site_inquiries order by created_at desc;`.

**Videos.** Uploaded straight to the server's file store (streamed to disk, content-checked, 100 MB cap,
MP4/WebM only); served with range requests so they seek. Nothing is transcoded: the editor must upload an
H.264 MP4. Nginx's `/api/` limit (210 MB) already covers it.

**Known limits.** Images are not cropped on upload (CSS crops them). No nginx-level rate limit on
the login (the app-level lockout applies). Slugs can't be renamed.
