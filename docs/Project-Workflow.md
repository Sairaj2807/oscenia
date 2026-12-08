# Oscenia ERP: how a project flows, from first quote to closed books

*Written 7 Dec 2026, updated 8 Dec 2026 with the new role names, for the people who run Oscenia's events: marketing and client relations, project managers, operation and finance, experience design and the CEO. It follows one project from the day a client asks for a price to the day the books for it are closed. Everything here comes from how the live system is built; where something is good practice rather than something the system enforces, the text says so.*

---

## 1. The whole journey on one page

Every record in the ERP hangs off one number, the **Project ID** (for example `EVT-2026-GALA-01`). The journey has six phases:

```
 1 PREPARE        2 QUOTE          3 WIN             4 PRODUCE                 5 DELIVER        6 CLOSE
 client, vendors  quotation  -->   down payment -->  7 milestones      -->     event day   -->  rating, bonus,
 stock ready      (+ MoU)          = PROJECT ID      (design ... execution)    + check-in       P&L, books
                                   created           money in / money out
```

**The rule that makes the system work:** a project is only born when money is confirmed. Confirming the **down payment** creates the Project ID, the billing schedule and the first accounting entry together, in one step. After that, every purchase, task, invoice, stock movement and payment is tagged with that Project ID, so the profit and loss of the event builds itself.

**Nobody re-types anything.** A quotation becomes a project. A project's billing plan becomes invoices. A purchase becomes a bill. A payment becomes a journal entry. The journal feeds the income statement and balance sheet.

---

## 2. Who does what

| Role | Their part in the journey |
|---|---|
| **Marketing & Client Relations** | Keeps the client record, writes the quotation, gets it accepted, moves the project between stages, earns commission on won projects |
| **CEO** | Sees everything, approves anything, manages users and which screens each role can open |
| **Operation & Finance** | Confirms the down payment, issues invoices, receives payments, approves cash out (purchase orders, advances, crew bonuses), posts journals, closes the month |
| **Project Manager** | Runs the project day to day: tasks, team, stages, invitations; raises purchase orders and cash advances **but cannot approve or pay them** |
| **Experience Design & Editing** | Designs the event pages, invitation templates and publishes invitations; reads the projects they work on, with no money screens |
| *(Warehouse duties)* | Checks equipment and consumables out and back in, progresses delivery orders, files expenses and advance requests |
| **Team Member** | Works the tasks assigned to them and chats. No finance access |

Which **screens** each role can open is shown on the *Role permissions* page (CEO only). Who may **approve or pay** inside a screen is fixed (section 12).

---

## 3. Phase 1: Prepare (before any project exists)

These are set up once and reused by every project.

1. **Client record (CRM & Clients).** Name, contacts, birthday, company anniversary, preferences. The record collects project history and lifetime value over time. A daily job reminds Marketing & Client Relations 7 days before a client's birthday or anniversary.
2. **Vendors (Vendors).** Each vendor moves through a lifecycle: *Prospect, Onboarding, Approved, Active* (and *On hold* or *Blacklisted*). **Only Approved or Active vendors can be given a purchase order.** Onboarding has a checklist (tax number, bank account, contact person, signed MoU, reference check) and only Operation & Finance or the CEO approves.
3. **People and divisions.** The CEO creates users (Users page). The Project Manager decides who works on which project (Workspace, *Team & access*).
4. **Stock and assets (Warehouse).** Consumables (tape, batteries) and fixed assets (sofas, lighting, truss) are recorded with quantities.
5. **Chart of accounts and tax rates** are already set; Operation & Finance maintains them.

---

## 4. Phase 2: Quote

**Screen: Quotations & MoU. Owner: Marketing & Client Relations.**

1. Marketing & Client Relations creates a **quotation** for a client: line items, contract value, margin. Status starts as *Draft*.
2. When it is sent, the status becomes *Sent*. A branded PDF or MoU can be downloaded.
3. The client accepts (status *Accepted*) or declines (*Declined*). Marketing & Client Relations or Operation & Finance can cancel or decline a quotation.
4. **An accepted quotation is a ready deal that waits for money.** No project exists yet.

*Good practice:* before sending, run the numbers in the **Profit Simulator** (Finance menu) to check margin and break-even.

---

## 5. Phase 3: Win. The down payment creates the project

**Screen: Finance & Invoicing. Owner: Operation & Finance (or CEO).**

### 5.1 Choose how the client pays
The billing plan splits the contract into **stages**. The system offers presets (for example 50% down payment and 50% final, or 75% and 25%) and also accepts custom stages, each as a percentage or fixed amount, due either relative to signing or relative to the event date (for example the final payment 7 days before the event). Stage amounts must add up to the contract value.

### 5.2 Press *Confirm Down Payment*
A pop-up shows the accounting entry **before** anything is saved. You can check or edit:

- **Date on receipt** (the date on the paper) and **Date received** (the date reports use)
- the memo, the cash or bank account, and the **PPh 23** withholding tax (on or off, and the amount)
- the journal lines themselves, for example adding a bank-charge line

The confirm button works only when **debits equal credits**. The accounts-receivable line is locked, because it clears the invoice at its full amount.

### 5.3 What the system does at once, in a single step
If any part fails, none of it is saved.

1. **Creates the project** and its **Project ID**, at stage **DP Paid**.
2. **Creates one invoice per billing stage.** The first is issued and marked paid by this receipt. Every later stage is a **Scheduled** invoice: a plan, not yet a debt, and kept out of receivables until issued.
3. **Posts the journal entries** for the down-payment invoice and the money received.
4. **Updates cash, receivables and the project's P&L.**

It is safe to press twice: a quotation can only ever produce one project. A mistaken confirmation can be undone with the *undo down payment* action.

**This is the moment the project is "won".** The project now appears on the Projects board, in the Workspace, and in the sales report.

---

## 6. Phase 4: Produce. The seven milestones

**Screen: Projects (board and timeline). Owner: Project Manager, with Marketing & Client Relations.**

A project moves left to right through seven stages. Each can be moved with **advance** on the card, or by dragging the card on the board. A project can also be moved back one stage (**revert**) if something was moved by mistake. Every move is recorded with who moved it and when.

| # | Stage | What it means | Typical work happening |
|---|---|---|---|
| 1 | **DP Paid** | Money is in, project is live | Kick-off, assign the team, create the workspace tasks, open the project's chat channels |
| 2 | **Design Uploaded** | The creative team has produced the design | Upload design files and 3D layouts to the project (versions are kept) |
| 3 | **Client Approval** | The client is reviewing | Client comments and approves the design; revisions are uploaded as new versions |
| 4 | **Vendor Dispatch** | Suppliers are booked and sent | Raise purchase orders, request cash advances, prepare delivery orders and equipment |
| 5 | **Execution Event** | The event takes place | Check-in of guests, on-site work, expenses filed |
| 6 | **Post-Event Feedback** | Event is over; client is asked for a rating | Project Manager copies the client's survey link and sends it; the rating decides the crew bonus |
| 7 | **Finished** | Everything is closed out | Final payment collected, bills paid, equipment returned |

**Important facts the system enforces:**

- A **cancelled** project cannot be moved.
- Moving *backwards* out of Post-Event Feedback **withdraws the client's rating**, and the crew bonus pool it produced goes with it, because a bonus must not outlive the event that earned it. Once the bonus has been paid out, nothing is withdrawn: that money has moved.
- Stage changes are by people. The system does **not** create purchase orders, tasks or stock movements for you when a stage changes. The stage tells everyone where the project is; the work in each stage is done in the screens described below.

### 6.1 Running the work: Workspace and Chat

**Workspace & Tasks.** Each project has a task board. A task goes through **assign, start, submit for approval, first approval, final approval**:

1. The assignee presses **Start**, then **Submit for approval** (only the assignee can submit).
2. The **division leader** (Field, Design, Production...) gives approval stage 1.
3. The **Project Manager** gives the final approval (stage 2).
4. Nobody approves their own work. A blocked task needs a reason, and the reason is shown on the *Blocked & overdue* board. A rejected task goes back to *In progress* with a comment.
5. Files (PDF, JPG, PNG, Word, up to 10 MB each) can be attached. The activity trail records who did what and when.

**Team Chat.** Every project has its own chat server with channels per division, voice channels for calls, and direct messages. People are **@mentioned** and tasks are linked with `#T-...`. A locked channel can be requested and a leader approves. Calls produce meeting records and minutes whose readers the host controls.

### 6.2 Collecting the rest of the money (money in)

**Screens: Accounts Receivable, Finance & Invoicing. Owner: Operation & Finance.**

1. A **Scheduled** invoice is **issued** when its stage is due (for example the final settlement before the event). It then appears in receivables as *Unpaid*.
2. When the client pays, Operation & Finance presses **Receive payment**. The same review pop-up appears (dates, memo, bank account, tax, lines).
3. The invoice becomes *Partially paid* or *Paid*. Receivables ageing shows what is overdue and how long.
4. Nothing is posted twice: each payment clears the matching invoice.

### 6.3 Spending money (money out)

There are three ways cost enters a project. All carry the Project ID, and all show up in the Project P&L.

**A. Purchase orders to vendors (Vendors > Purchase Orders). Raised by Project Manager, Marketing & Client Relations, Operation & Finance or CEO. Approved and paid by Operation & Finance or CEO.**

```
Draft  ->  Approved  ->  DP Paid  ->  Settled        (or Cancelled)
```

1. Pick an **Approved or Active** vendor and the project. The **3-vendor cost comparison** flags the lowest quote.
2. The order is saved as *Draft*. Operation & Finance or the CEO **approves** it.
3. Operation & Finance pays the vendor's **down payment** (the review pop-up appears) and the order becomes *DP Paid*.
4. As the vendor works, the delivery status moves from *Not started* to *In progress* to *Delivered*. The **PO pipeline** view shows five columns: PO Issued, DP Paid, In Progress, Delivered, Fully Paid.
5. When the vendor invoices and delivers, Operation & Finance **settles** the order, paying the rest. The order becomes *Settled*. Any difference between the order and the final bill is recorded as a variance.
6. Vendor bills sit in **Accounts Payable** until paid. Paying a bill uses the same review pop-up.

**B. Expense requests and cash advances (Procurement). Raised by Project Manager, Operation & Finance, Marketing & Client Relations and others. Approved by Operation & Finance or CEO.**

```
Draft  ->  Pending  ->  Approved  ->  Disbursed  ->  Completed        (or Rejected)
```

1. The requester chooses the project, amount and category, and attaches proof (a receipt photo).
2. It is submitted straight to **Pending** for Operation & Finance.
3. Operation & Finance **approves** (or rejects). A **cash advance** moves money from the main bank account into the operational petty-cash float when disbursed.
4. Spending against the advance is filed as an **expense report**; when completed, it is posted against the petty-cash balance as a journal entry.

**C. Crew and incentives.** Dealt with in Phase 6.

### 6.4 Budget control

**Screen: Budgeting.** The project has **ceilings** per cost category. The system compares **estimated against realised** cost and shows the live margin. **Going over a ceiling raises a red flag** to the CEO and Project Manager. Operation & Finance and Project Managers can open it; the Project Manager watches, Operation & Finance acts.

### 6.5 Equipment and logistics

**Screen: Warehouse. Owner: Operation & Finance (Project Manager can check stock).**

There are two kinds of stock, handled differently:

| Kind | Examples | What happens when it leaves for the event |
|---|---|---|
| **Consumables** | Tape, cable ties, batteries | Stock goes down for good and the cost is charged to the project |
| **Fixed assets** | Sofas, lighting, truss | Stock is **not** reduced. It moves to an *In-Transit* virtual warehouse and stays on the company's books as an asset |

1. A **delivery order** lists what goes to the event. It can be printed as a **digitally signed PDF**, and the system prevents **double-booking** the same item for two events.
2. Operation & Finance staff progress the delivery order as items are packed, sent and delivered.
3. After the event, staff **check in** every returned fixed asset. Items still In-Transit after the event are the ones to chase.

---

## 7. Phase 5: Deliver. Event day

**Screen: Events & Invitations. Owner: Project Manager (publish), anyone with the screen can send.**

Run in parallel with the stages above, usually between Client Approval and Execution:

1. **Create the event** (client, date, venue). Pick one of six invitation templates (or a template from your design team).
2. **Fill in the invitation:** cover, message, date and venue, gallery, video, music, RSVP questions (up to 10 custom ones), party size up to 50.
3. **Send the client their private link.** The client designs and presses *Submit for review*. Staff review, then **Publish**. Guests only ever see what has been published.
4. **Add guests** (one at a time or by CSV import) with category (VIP, Media, Regular, Vendor) and table.
5. **Send invitations** by WhatsApp, email or both, now or scheduled. Each guest gets a **personal link** showing their name, RSVP and **QR code**.
6. **Reminders** can be set before the event, and a **thank-you** after it (using `{feedback}` for your feedback link).
7. **On the day:** the **Check-in** tab, set to a checkpoint (Main Entrance, VIP Lounge...). Scan the guest's QR code or search the name. The system warns on a repeat scan or a guest outside the checkpoint's categories; staff can still let them in. Walk-ins can be registered. Every scan is logged with place and time.
8. **After the event:** the **attendance report** shows who came and who did not, with internal notes for no-shows.

---

## 8. Phase 6: Close. Feedback, crew bonus, profit and the books

### 8.1 Client feedback
**Nobody receives the rating form automatically. A person sends it.**

1. Move the project to **Post-Event Feedback**. The client's link does not work before this stage.
2. A Project Manager (or the CEO) opens the project and presses **Copy client survey link**, then sends it to the client by WhatsApp or email themselves.
3. The client opens the link (no sign-in) and taps **1 to 10 stars**. The score is stored against the project.
4. The link works for **30 days**. **Make a new survey link** replaces every copy already sent.
5. The client can change their rating **until the crew bonus has been paid**. After that the rating is locked, because it is what was paid on.

### 8.2 Crew bonus
**Screen: Crew & Incentives. Owner: Operation & Finance or CEO.**

```
bonus per crew member = base rate  x  (rating / 10)
```

- A **minimum rating** policy applies: below it, no bonus is paid.
- Operation & Finance reviews the pool and presses disburse. The payment is **posted to the ledger against the project**, so it appears in the project's costs.

### 8.3 Sales commission
**Screen: Sales Report.** Compiled automatically from projects that are won. Commission is a percentage of **net contract value**, shown per salesperson with a monthly leaderboard.

### 8.4 Final payment and clean-up
Before marking a project **Finished**, check:

- [ ] The final invoice is **Paid** (Accounts Receivable shows nothing outstanding for the project)
- [ ] Every vendor purchase order is **Settled** and every bill is **Paid**
- [ ] Cash advances are **Completed** with expense reports filed
- [ ] All fixed assets are **checked back in**
- [ ] The client's rating is in and the crew bonus is paid
- [ ] The event's attendance report is saved

### 8.5 Profit and loss
**Screen: Project P&L.** Revenue, direct costs by category and margin for this project alone, kept apart from the office's monthly overheads. It updates as entries are posted, so it is always current. Compare it with the budget.

### 8.6 The books
**Screens: Accounting, Chart of Accounts, Fixed Assets.** Every step above posted a balanced **journal entry**. They flow into the **general ledger**, the **income statement** and the **balance sheet** without extra typing. At month end Operation & Finance runs **depreciation** for fixed assets and **closes the period**. A closed month cannot be changed by accident.

---

## 9. What happens when plans change

| Situation | What to do | What the system does |
|---|---|---|
| Down payment confirmed by mistake | Operation & Finance uses *undo down payment* | Undoes the down payment and the entries it made |
| Project moved to the wrong stage | Move or revert it | History keeps who moved it and when |
| Moved back out of Post-Event Feedback | Move it | The client's rating and unpaid bonus pool are withdrawn |
| Client cancels | Operation & Finance or CEO cancels the project | Cancelled project can no longer be moved |
| Invoice or payment date differs from the paper | Use both date fields in the pop-up | Reports use the **date received**; the receipt date is kept on the entry |
| A cost goes over the budget ceiling | Review it | Red flag sent to the CEO and Project Manager |
| Vendor not yet approved | Approve the vendor first (Operation & Finance or CEO) | A PO cannot be raised against them |

---

## 10. What each role does at each phase

| Phase | Marketing & Client Relations | Project Manager | Operation & Finance (incl. warehouse) | Experience Design | CEO |
|---|---|---|---|---|---|
| Prepare | Client records | Team and access | Chart of accounts, vendor approval, stock | Invitation templates | Users, role permissions |
| Quote | Writes and sends | | | | Can do all |
| Win | Gets it accepted | | **Confirms down payment** | | |
| Produce | Moves stages | Tasks, stages, POs requested | **Approves and pays**, issues invoices, delivery orders, stock | Event pages and designs | Approves anything |
| Deliver | Events (view) | **Publishes invitations**, runs check-in | Equipment out | **Publishes invitations** | |
| Close | Commission report | Sends survey link, watches P&L and budget | **Bonus, receipts, period close** | Returns checked in | Sees the numbers |

---

## 11. The seven automatic things

Behind the scenes the system does these on its own:

1. **Confirming a down payment** creates the project, the billing schedule and the first journal entry together.
2. **Every posting** (receipt, bill, payment, bonus) writes a balanced journal entry that feeds the ledger and reports.
3. **A cash advance or expense** moves the petty-cash balance when completed.
4. **Consumables leaving the warehouse** reduce stock and charge the cost; **fixed assets** go In-Transit and stay on the books.
5. **A cost over a budget ceiling** raises a red flag.
6. **Reaching Post-Event Feedback** switches the client's rating link on (staff still send it), and the rating then drives the crew bonus.
7. **A daily job** reminds Marketing & Client Relations of client birthdays and anniversaries, with message drafts.

---

## 12. Who may approve or pay (button-level rules)

These are fixed in the system. The CEO can do everything. A tick means that role may do it.

| Action | Operation & Finance | Project Manager | Marketing & Client Relations | Experience Design |
|---|:-:|:-:|:-:|:-:|
| Post or adjust journal entries | ✓ | | | |
| Manage chart of accounts | ✓ | | | |
| Capitalise assets, run depreciation | ✓ | | | |
| Change tax rates | ✓ | | | |
| **Approve and disburse cash** | ✓ | | | |
| **Approve a purchase order** | ✓ | | | |
| **Pay a purchase order** | ✓ | | | |
| Approve crew incentives | ✓ | | | |
| Confirm a client down payment | ✓ | | | |
| Raise a purchase order | ✓ | ✓ | ✓ | |
| Request a cash advance | ✓ | ✓ | | |
| File an expense report | ✓ | ✓ | | |
| Advance a project stage | | ✓ | ✓ | |
| Move a project back a stage | ✓ | ✓ | | |
| Cancel a project | ✓ | | | |
| Cancel or decline a quotation | ✓ | | ✓ | |
| Check stock in and out | ✓ | ✓ | | |
| Add stock items, progress a delivery order | ✓ | | | |
| Add or edit client records | | | ✓ | |
| Edit MoU / proposal templates | | | ✓ | |
| Prepare marketing campaigns | | | ✓ | |
| Publish an invitation | | ✓ | | ✓ |
| Design invitation templates | | ✓ | | ✓ |
| Set division, role and who is on a project | | ✓ | | |
| Copy and send the client survey link | | ✓ | | |
| Create and manage users | CEO only | | | |

**The principle:** a Project Manager can *ask* for money to be spent, but only Operation & Finance (or the CEO) can *approve* and *pay* it. This is deliberate, and it is enforced on the server, not just hidden in the menu.

---

## 13. A worked example

*"Aurora Bank Annual Gala", contract 400,000,000, paid 50% down and 50% before the event.*

1. **Prepare.** Aurora Bank is already a client with a birthday reminder set. The lighting vendor is *Approved*.
2. **Quote.** Marketing & Client Relations drafts a quotation for 400,000,000 and sends it. The client accepts. Status: *Accepted*.
3. **Win.** Operation & Finance opens Finance & Invoicing, chooses the 50% preset, presses **Confirm Down Payment**, checks the pop-up (200,000,000 received, PPh 23 as agreed) and confirms. The system creates **EVT-2026-GALA-01** at stage **DP Paid**, with a second *Scheduled* invoice for 200,000,000 due 7 days before the event.
4. **Produce.**
   - Project Manager adds the team in *Team & access* and creates tasks. Design uploads files, moves the project to **Design Uploaded**, then **Client Approval** once the client signs off.
   - Project Manager raises a PO to the lighting vendor and a cash advance for the field team. Operation & Finance **approves** both, pays the vendor's down payment (order *DP Paid*) and **disburses** the advance.
   - Project moves to **Vendor Dispatch**. Operation & Finance creates the delivery order and the sofas and truss go *In-Transit*.
   - Operation & Finance **issues** the final invoice and receives the second 200,000,000. Receivables shows nothing outstanding.
5. **Deliver.** The invitation was published and sent three weeks earlier. On the night, staff scan QR codes at the Main Entrance. Project moves to **Execution Event**.
6. **Close.** Project moves to **Post-Event Feedback**; the Project Manager copies and sends the survey link, and the client rates it **9.2**. Operation & Finance reviews the crew bonus pool (base rate x 0.92 for each person) and disburses it. Operation & Finance checks all fixed assets back in. Vendors are settled and paid. The project moves to **Finished**. The Project P&L shows revenue, costs and margin; the budget shows no breach; the month is closed at month end.

---

## 14. Quick reference: where to do each thing

| I want to... | Go to |
|---|---|
| Quote a client | Quotations & MoU |
| Start a project (client paid) | Finance & Invoicing > Confirm Down Payment |
| See where every project is | Projects (board / timeline) |
| Assign work and approve it | Workspace & Tasks |
| Talk to the team | Team Chat |
| Order from a vendor | Vendors > Purchase Orders |
| Ask for cash or file an expense | Procurement |
| Record money received | Accounts Receivable > Receive payment |
| Pay a vendor | Accounts Payable or Purchase Orders |
| Check budget | Budgeting |
| Move equipment | Operation & Finance |
| Run an event and guests | Events & Invitations |
| Pay the crew bonus | Crew & Incentives |
| See project profit | Project P&L |
| See the full books | Accounting |
| Add a user / change screens a role can open | Users / Role permissions (CEO) |

---

*Source of truth: the rules above come from the ERP's own code (`erp-backend`) and its product requirements (`docs/PRD-ERP-Oscenia.md`). If this guide and the system ever disagree, the system is right; please tell the developer so the guide can be corrected.*
