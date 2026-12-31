# Changelog (production deploys)

One entry per change that reached https://osceniaevents.com. Newest first. Add an entry whenever you deploy.
Backups are in `/srv/oscenia/backups/` on the server; `Alembic` is the database head after the deploy.

## 31 Dec 2026 (21:23 IST): Sender and billing addresses on quotations and invoices
Code `6617b81` on `main`. Backup `/srv/oscenia/backups/before-addresses-20261231-212236.sql.gz`. Alembic head
`c7f0b2d4e596`. Live release `20261231-212259` (ERP bundle `index-CqvWAdiT.js`); rollback target `20261230-233950`.
Smoke test 11/11; `fyers_v2` untouched.
Client request: every quotation and invoice must show the company address and the client's billing address, but
there was nowhere to enter them.
- Alembic c7f0b2d4e596: document_settings.company_name / company_address (printed as FROM, part of the frozen
  document look) and clients.address (printed as BILL TO). Backup first.
- ERP: Document look has a **Company (sender)** section; the client's billing address is entered on the quotation
  form, in CRM (Add client) and on Client 360 (pencil next to Billing Address). Quotation and invoice PDFs print a
  FROM / BILL TO block under the facts when at least one address is filled in. The client address is read from the
  client record at print time (editing it changes later prints). Looks frozen before this release take today's
  company address, because they have none of their own.

## 30 Dec 2026 (23:40 IST): Cash Flow report with filters (ERP only)
- The Total Cash page is now a Cash Flow report: period presets and dates, account / direction / project / search
  filters, opening-in-out-net-closing tiles, a month table, where cash came from and went, CSV export; sidebar entry
  renamed "Cash Flow". `erp-frontend/src/pages/Cash.jsx`. Code `1a042be` on `main`. Live release `20261230-233950`
  (ERP bundle `index-CZrgA_CD.js`); rollback target `20261230-233254`. No backend or database change (Alembic stays
  `b6e9a1c3d485`). Smoke test 11/11; `fyers_v2` untouched.

## 30 Dec 2026 (23:33 IST): Issued documents keep their look, chat for the CEO, add project by hand, "Oscenia Workspace"
Code `7ca108a` on `main`. Backup `/srv/oscenia/backups/before-look-versions-chat-projects-20261230-233201.sql.gz`.
Alembic head `b6e9a1c3d485`. Live release `20261230-233254` (ERP bundle `index-EP5812b9.js`); rollback target
`20261230-224400`. Smoke test 11/11; `fyers_v2` untouched. After the migration: 2 CEO logins are workspace PMs
(M-05, M-06), company `#general` exists, 3 sent/accepted quotations were frozen to the look in force.
- **Add project by hand:** `POST /projects` (CEO, PM) and an **Add project** button on the Projects board. No quotation
  or invoices; starts at the first stage. Audit action `project.create`.
- **Names:** the sign-in heading reads "Oscenia Workspace" (was "Finance & Operations"); the sidebar subtitle reads
  "OSCENIA WORKSPACE" (was "ERP · OPERATIONS").
Client feedback: editing the Document look changed every quotation and invoice already issued; the client's
signature block had no place to write a title; and it was missing from draft and sent quotations.
- Backend + database (Alembic `a5d8f0b2c374` after `z4c7e9a1b263`): `document_look_versions`, `quotations.doc_look_id`
  (set on send / accept) and `invoices.doc_look_id` (set on issue); the migration freezes everything already sent or
  raised at today's look. `GET /document-settings/versions/{id}`. Backup first.
- ERP: PDFs for sent quotations and raised invoices are drawn from their frozen look; the client block (Name, Title,
  Date write-in lines) prints on every quotation copy. Tests: backend 2631 passed (4 new), `npm run verify` passed.
- Team Chat for the CEO (Alembic `b6e9a1c3d485`, same release): every active CEO login without a workspace persona
  becomes the workspace PM (so the CEO can open Chat and create company channels and invite-only groups), and a
  company `#general` channel (open to everyone in the workspace) is created if none exists. Staff still need to be
  put in the workspace on the Users page to see it.

## 30 Dec 2026 (22:44 IST): Payment information box also on quotations and MoUs (ERP only)
- Client request: the bank box (bank, account name, account no.) that invoices print now also prints on quotations
  and the accepted MoU, under the payment schedule, whenever a bank field is filled in under Document look.
  `erp-frontend/src/lib/pdf.js`. Code `a0a4d3b` on `main`. Live release `20261230-224400` (ERP bundle
  `index-DDvrNpTK.js`); rollback target `20261230-223812`. Smoke test 11/11; `fyers_v2` untouched.
- **Incident, about 1 minute:** the first attempt returned HTTP 500 on the whole site. The shipping script pruned old
  releases with `ls -1dt | tail -n +5`, which sorts by modification time; `cp -a` keeps the source folder's old time,
  so the brand-new release sorted as "oldest", was deleted, and the `site` link pointed at nothing. Fixed by
  re-pointing `site` at `20261230-223812` (instant), then shipping again. The script now prunes by name, keeps five,
  and never removes the live release.

## 30 Dec 2026 (22:38 IST): Neater facts block on every PDF (ERP only)
- Client feedback: the Invoice No. / Project / Bill To / Due block looked untidy because label and value were one
  string. Labels now sit in a grey column and values line up in a second column (`infoBlock` in
  `erp-frontend/src/lib/pdf.js`), on invoices, quotations and MoUs, delivery orders, purchase orders, journal vouchers,
  P&L and the vendor attachment page. No backend or database change (Alembic stays `z4c7e9a1b263`).
- Live release `20261230-223812` (ERP bundle `index-DnRl6UOn.js`); rollback target `20261229-184146`. Smoke test
  11/11; `fyers_v2` untouched. Code `5c2aded` on `main`.

## 29 Dec 2026 (18:41 IST): Document look + richer quotation lines (ERP and backend)
Built from the client's invoice-generator reference. Backend plus ERP release, Alembic `y3b6d8f0a152` ->
`z4c7e9a1b263`. Backup `/srv/oscenia/backups/before-document-look-20261229-184004.sql.gz`. Live release
`20261229-184146` (ERP bundle `index-DUItiUTH.js`); rollback target `20261228-160640`; backend previous copy in
`/srv/oscenia/erp-backend.prev`. Smoke test 11/11; `fyers_v2` untouched and active. Not yet tried by a real user on live.
Details: `docs/Document-Look.md`.
- New company-wide record `document_settings` (`GET/PATCH /document-settings`; any login reads, CEO and Finance edit via
  the new action `edit_document_settings`): logo (size, offset, colour treatment, background knock-out, watermark),
  header / accent / paper colours, optional letterhead picture, bank box, footer contacts (WhatsApp, email, website),
  up to 6 saved signatories (drawn or uploaded, label / name / title, on-off) and a signature scale.
- Quotations: each line can carry a multi-line description and a quantity as written ("2 days"), display only
  (`quotation_lines.details`, `.qty_label`). Invoices have no line items in the ERP, so they get the look, the payment
  box and signatures only.
- PDFs: header, footer (now on every page, with contacts), page breaks for long quotations, payment box and signature row
  on invoices and quotations. Settings button "Document look" on the Quotations page.
- Checks: backend suite 2621 passed (14 new in `tests/test_document_settings.py`), `npm run verify` all passed, real Edge
  run of the modal and the generated PDF. Not run against a live server.

## 28 Dec 2026 (16:06 IST): Quotation client is picked from a list (ERP)
- Raising a quotation failed with "Cannot raise that quotation / has no server key, so a quotation cannot be raised
  for them". The Client box was free text and the save matched it to a saved client by exact name, so any typo, other
  case, or a client that was never saved found nothing.
- New Quotation now has a Client dropdown of the saved clients (locked when editing: the API cannot move a quotation to
  another client) and sends the client's key. `quotationBody` falls back to an exact name, then a name that differs only
  in case or spaces. An unsaved client gets "not a saved client. Pick one from the list, or add it under CRM first".
  `erp-frontend/src/pages/Quotations.jsx`, `src/lib/apiWrites.js`, three new checks in `scripts/verify-writes.mjs`.
  Checked afterwards: the purchase order, procurement request and delivery order forms already pick the vendor and
  project from dropdowns and send their keys, so they have no typed-name lookup and needed no change.
- Checked: `verify:writes` and `verify:render` pass; form exercised in Edge on an offline demo build. **Not exercised
  against the live server with a real client** (raise one after deploy to confirm).
- ERP release `20261228-160640` (previous `20261218-155441`, the rollback target; website folder carried over). ERP
  only: no backend, database or Nginx change. Commit `2756280`, on GitHub `main`. Shipped after the freeze window.
  `fyers_v2` not touched. New guide: [Quotation-Guide.md](Quotation-Guide.md).

## 18 Dec 2026 (15:54 IST): Services tiles and case hero fit phones and tablets
- On a ~360px phone the Services grid is two columns, so a tile is about 150x95px. The client name (4 lines)
  was cut off above the tile and the enlarged logo ran past the right edge; the case-page hero had the same
  cut-off logo, and tablet widths (640-1024px) were cropped too (made worse by the 14 Dec logo enlargement).
- Below `lg` a tile's caption is a column: logo top right (held inside the tile), name (max 2 lines) and type
  (1 line) bottom left. From `lg` up it is the row it was, with the same sizes (desktop geometry unchanged).
  Case hero: logo top right and a smaller title below `md`; unchanged from `md` up. `website/src/pages/Services.jsx`,
  `website/src/pages/ServiceCase.jsx`. Website only: no backend, database, Nginx or ERP change.
- Checked at 13 widths (360-1440px) in Chromium, WebKit and Firefox, locally and again on the live site:
  nothing cropped, no overlaps. Not tested on real phones.
- Website release `20261218-155441` (previous `20261218-150350`, the rollback target; ERP folder carried over).
  Commit `d29f57c`, on GitHub `main`. Shipped after the freeze window (15:54 IST). `fyers_v2` not touched.

## 18 Dec 2026 (15:03 IST): Client logo marquee fixed
- The Home client strip showed blank space on the right, logos disappearing and popping in, and a snap every
  loop. Causes: lazy images have no width until they load, so the track was measured too short and grew while
  sliding; spacing was a flex `gap`, so `translateX(-50%)` fell half a gap (48px desktop, 32px mobile) short of
  the real repeat distance; one copy of the list was sized by item count and could be narrower than a wide
  screen (about 670px blank at 2560px).
- `website/src/components/LogoMarquee.jsx` now: pads each item instead of using `gap`; repeats the list until a
  group is wider than the strip (re-measured on resize); slides by the measured pixel distance with a Web
  Animation at the old pace (about 49px/s desktop, 37px/s phone); waits for every logo to load, then fades in;
  drops a logo that fails to load; carries on from the same point after a resize. Reduced motion is still respected.
- Tested in Chromium, WebKit, Firefox and Edge: 16 size/engine combinations, a 3-minute run (4.6 cycles, constant
  speed, never blank), slow loading, resize, tab switch, navigating away and back (76/76). **Not tested on real
  Safari or an iPhone** (the client's recording was Safari): ask them to confirm.
- Website release `20261218-150350` (previous `20261214-195616`). Commit `1bac988`. Shipped inside the freeze
  window on the owner's explicit override. `fyers_v2` not touched.

## 14 Dec 2026 (19:56 IST): QR camera scanner for event check-in (ERP)
- Events > Check-in > Scan QR now opens the device camera (back camera on a phone) and reads the guest's QR,
  instead of only a tray of simulated codes. `erp-frontend/src/components/events/QrCameraScanner.jsx` uses the
  browser's `BarcodeDetector` where there is one, otherwise `jsqr` (new ERP dependency, loaded on demand as its own
  chunk). A scan goes through the existing check-in path, so repeat-scan and checkpoint warnings and the scan log
  are unchanged. No camera, refused permission, busy camera or non-https shows a message; typing a code, the tray
  and search by name or phone still work. The camera is released after a scan and when the window closes.
- Tested headless with a fake camera in a local demo build (21/21); the `BarcodeDetector` path was **not**
  exercised (that Edge has none), and it has **not been tried on a real phone camera** with a printed QR.
- ERP release `20261214-195616` (previous `20261214-150629`; the website folder carried over). Commit `b5379be`.
  ERP only: no backend, database or Nginx change. Shipped outside the freeze window.

## 14 Dec 2026 (15:06 IST): Bigger portfolio logos; site music pauses during videos
- Logo badges on Services tiles and case pages lose the gold disc and show the client's logo on its own
  transparent background, sized by height (later refit for phones, see 18 Dec). `LogoBadge` in `Services.jsx`.
- `website/src/components/Sound.jsx`: the ambient music fades out (0.4s) when a video with sound plays and back in
  when it pauses, ends, is removed or the visitor leaves the page. Muted videos (hover previews) are ignored and a
  visitor who turned sound off stays muted. Tested in Edge (13/13).
- Website release `20261214-150629` (previous `20261210-230301`). Commit `47ddfb0`. Shipped inside the freeze
  window on the owner's explicit override. `fyers_v2` not touched.
- Lesson: a multi-line command passed to `ssh-run.py` from PowerShell is split into separate commands. The first
  attempt did that (harmless here, checked afterwards). Upload a script with `--put` and run `bash /root/x.sh`.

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
