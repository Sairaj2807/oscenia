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

## Technical notes
- Table `document_settings` (single row, id 1) and `quotation_lines.details` / `.qty_label`; migration `z4c7e9a1b263`.
- API: `GET /document-settings` (any login), `PATCH /document-settings` (action `edit_document_settings`). Pictures are
  PNG/JPEG/WebP data URLs, checked by magic bytes; logo/letterhead up to 1,000,000 characters, signatures 300,000.
  The browser resizes pictures before upload. An empty string clears a picture.
- Frontend: `src/lib/docSettings.js` prepares the logo on a canvas and hands the look to `src/lib/pdf.js`
  (`getBrand()`); the store subscription applies it after sign-in and after each save.
- Not covered yet: purchase order, delivery order, voucher and P&L PDFs take the colours, logo and footer (they share
  the header and footer) but have no payment box or signature row.
