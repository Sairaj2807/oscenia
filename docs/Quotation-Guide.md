# How to create a quotation (step by step)

For anyone on the team who raises quotes in the ERP at https://osceniaevents.com/erp/. No technical knowledge is
needed. Screen names are as they appear in the ERP.

**Who can do it:** anyone whose role has the **Quotations & MoU** screen: the CEO, Operation & Finance, and
Marketing & Client Relations by default. The CEO can grant it to other roles under Role permissions (see
[Roles-and-Permissions.md](Roles-and-Permissions.md)). If you do not see "Quotations & MoU" in the left menu, ask the CEO.

## Before you start (one minute)

A quotation is always raised **for a client that is already saved**. You pick the client from a list, you do not type it.

1. Open **CRM & Clients** in the left menu.
2. Look for the client. If they are there, go to "Step by step" below.
3. If not, click **Add client**, fill in at least the name, and save. The client now exists on the server.

Have these ready: the event type (for example Product Launch, Gala), the event date, the scope of work as lines with a
**sell price** (what the client pays) and an **estimated cost** (what it costs us), and how the client will pay
(for example 50% on signing, 50% a week before the event).

## Step by step

1. **Open Quotations & MoU.** Left menu, under Sales. The top shows Open Pipeline, Accepted (Won), number of
   quotations and Win Rate. Every quotation is listed below as a card.
2. **Click New Quotation** (top right, gold button). A window opens.
3. **Client.** Open the dropdown and choose the client. If the list is empty, the window says "No clients yet": add the
   client under CRM first (see above), reload the page, and start again.
4. **Event Type.** Type what the event is, for example "Product Launch" or "Gala".
5. **Event Date.** Pick the date of the event. The form starts with a placeholder date, so always set the real one.
   Payment dates that count from the event are worked out from this.
6. **Down payment (DP) preset.** Click a preset to fill the payment stages in one go:
   - **50%**: half on signing, half a week before the event.
   - **75%** and **100%**: the other standard schedules.
   - **30 / 40 / 30**: three stages.
   - **Custom**: lit automatically once you change any stage yourself.
7. **Payment stages (to customise).** Each row is one payment:
   - *Stage*: its name (Down Payment, Final Settlement, or your own).
   - *Basis*: **%** of the contract, or **Rp** for a fixed amount.
   - *Value*: the percentage or the amount.
   - *Due*: a number of days and a starting point, **from signing** or **from the event date**. A negative number
     means before (for example -7 from the event date is one week before).
   - **Add stage** adds a row; the X removes one (at least one stays).
   - The stages must add up to 100% of the contract. If they do not, an amber warning shows and the Create button is
     locked. Click **Balance to contract value** to make the last stage cover the gap automatically.
8. **Check the Billing schedule and chart.** The box under the stages shows each payment with its real date and amount.
   The chart shows how much of the contract has been collected as each payment falls due.
9. **Proposal / MoU template.** Choose the document type. The "Clauses included" box shows exactly what the generated
   document will contain. Templates are edited under **Manage Templates** (top of the page, next to New Quotation).
10. **Line items.** Each line is one piece of scope:
    - *Scope*: the name (Venue & Staging, AV & Vendors, Crew & Production).
    - *Sell price*: what the client is charged, in rupiah.
    - *Est. cost*: what we expect to pay for it.
    - The small percentage at the right of each line is that line's margin: green 30% or more, gold 15 to 30%, red below 15%.
    - **Add line** adds a row; the X removes one.
    - Under each line, two optional boxes (added 29 Dec 2026): *Details* (several rows, printed in grey under the
      scope name on the PDF) and *Qty* (text such as "2 days", printed in its own column). They are for the reader
      only: the sell price is the line total and nothing is multiplied by the quantity.
    The three starter lines are examples. Replace or delete them.
11. **Read the totals at the bottom.** Contract Value, Estimated cost, Gross profit, Due on signing, and the number of
    billing stages. The **Margin** at the bottom left of the window is live. Aim for 30% or more (green) unless the
    CEO agrees otherwise.
12. **Click Create quotation.** It is disabled until a client, an event type and a valid payment schedule are set.
    A "Quotation created" message appears and the new card shows at the top with the status **Draft**.

## After you create it: the life of a quotation

| Status | What you can do | What it means |
|---|---|---|
| **Draft** | **PDF** (download), **Edit**, **Send**, **Decline** | Only we have seen it |
| **Sent** | **PDF**, **Edit**, **Mark accepted**, **Decline** | The client has it. Editing a sent quotation drops it back to Draft, so the client is re-sent the current numbers |
| **Accepted** | **MoU** (download), **To Finance** | The client agreed. The system makes the MoU and a pending deal for Finance, who confirm the down payment |
| **Declined** | Nothing | Closed. If a project already exists, any refund decision is made on the Projects board |

Typical flow: create, check the **PDF**, click **Send**, and when the client says yes click **Mark accepted**, then
use **To Finance** to hand over. Sending does not email the client by itself; download the PDF and send it your usual way.

## Editing a quotation

Click **Edit** on the card (before it is accepted). You can change the event type, date, payment stages, template
and line items. **The client cannot be changed** (the field is locked): decline it and create a new quotation for the
right client.

## If something goes wrong

| What you see | Why | What to do |
|---|---|---|
| Client dropdown is empty ("No clients yet") | No client is saved yet, or your role cannot see clients | Add the client under CRM & Clients, reload; if your role cannot see CRM, ask the CEO |
| "...is not a saved client. Pick one from the list, or add it under CRM first." | The client name does not match a saved client (older screens or another tab) | Reload the page, pick the client from the list |
| Create quotation is greyed out | Missing client or event type, or the stages do not add to 100% | Fill the gaps; use **Balance to contract value** |
| "Cannot reach that quotation" | The quotation exists only in your browser, not on the server | Reload; if it is gone, create it again |
| An action is greyed out (Edit, Decline) | Your role is not allowed to do it | Ask the CEO or Operation & Finance |
| An error you do not recognise | | Take a screenshot (with the message) and send it with the client name and time |

Note: until 28 Dec 2026 the Client box was a typed field and failed with "has no server key". It is now a dropdown;
if you still see that wording, reload the page (Ctrl+F5) to get the new version.

## Tips

- The logo, colours, bank box and signatures on the PDF are set once under **Document look** (CEO and Operation &
  Finance): see [Document-Look.md](Document-Look.md).
- Put real costs in **Est. cost**. With zero cost the margin shows as 100% and hides problems.
- Money is in rupiah (Rp). Type plain numbers, for example 150000000 for Rp 150,000,000.
- The standard payment schedule is 50% on signing and 50% a week before the event; change it only when agreed with the client.
- The client's name on the PDF is the saved client's name, so fix typos in the client record under CRM, not in the quotation.
