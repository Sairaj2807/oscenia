# Document look (logo, colours, payment box, signatures)

One company-wide setting that changes how invoices and quotations print. Opened from **Quotations → Document look**
(CEO and Finance only).

## What can be set
- **Logo**: upload, size, move right/down, colour treatment (original, accent, high contrast, white), remove a white or
  dark background, faint watermark behind the page, and whether the OSCENIA name prints beside it.
- **Colours**: header, accent and paper colour; optional letterhead/background picture with a strength slider.
- **Payment information**: bank name, account name, account no. Printed in a box on invoices when any is filled in.
- **Footer contacts**: WhatsApp, email, website. One line at the foot of every page.
- **Signatures**: up to 6 saved people (draw on the pad or upload), each with label, name, title and an on/off switch,
  plus one size slider. They print on invoices and quotations; an accepted agreement adds the client's blank block.
- **Preview invoice** draws a sample invoice with the unsaved choices. Cancel puts the saved look back.

## Quotation lines
Each line has an optional multi-line description and a free-text quantity ("2 days"). Both are display only: the line
amount stays the total, nothing is multiplied.

## Issued documents keep their look (added 30 Dec 2026)
Changing the Document look affects documents **from then on**. A quotation is frozen when it is **sent** (or accepted
without being sent) and an invoice when it is **raised** (issued); a draft quotation and a scheduled invoice still
follow the current look. Each frozen look is stored once in `document_look_versions` (identical looks share a row) and
the document points at it with `doc_look_id`. The PDF buttons on Quotations, Finance and Receivables draw the document
from that frozen copy (`src/lib/printLook.js`). `GET /document-settings/versions/{id}` reads one. The migration freezes
everything already sent or raised at the look in force on the day of the release.

## Sender and billing addresses (31 Dec 2026)
Under Document look, **Company (sender)** holds the company name and address (street, city, NPWP), printed as FROM on
every quotation and invoice. The client's billing address is kept on the client (CRM > Add client, Client 360 >
Billing Address, or the quotation form) and printed as BILL TO. Nothing is printed until an address is filled in.

## Client signature block (30 Dec 2026)
Quotations, drafts and sent ones included, always print the client's block next to Oscenia's saved signatories, with
lines to write **Name**, **Title** and **Date**. Its heading is the template's "client signature line" text.

## Technical notes
- Table `document_settings` (single row, id 1) and `quotation_lines.details` / `.qty_label`; migration `z4c7e9a1b263`.
- API: `GET /document-settings` (any login), `PATCH /document-settings` (action `edit_document_settings`). Pictures are
  PNG/JPEG/WebP data URLs, checked by magic bytes; logo/letterhead up to 1,000,000 characters, signatures 300,000.
  The browser resizes pictures before upload. An empty string clears a picture.
- Frontend: `src/lib/docSettings.js` prepares the logo on a canvas and hands the look to `src/lib/pdf.js`
  (`getBrand()`); the store subscription applies it after sign-in and after each save.
- Not covered yet: purchase order, delivery order, voucher and P&L PDFs take the colours, logo and footer (they share
  the header and footer) but have no payment box or signature row.
