# Florida Bar — membership data request (ready to send)

**How to send:** fill in the official form (link below), attach it to the email, and send to
**membershipdatarequest@floridabar.org**. Questions: 850-561-5730 or 850-561-5722.

Form: https://www-media.floridabar.org/uploads/2026/06/Request-for-Florida-Bar-Membership-Data.pdf

## What to tick on the form

| Field | Choose |
|---|---|
| Entity type | Members in good standing |
| Location | In-state (Florida offices). Optional: both |
| Circuits / counties | All — or, for a first test: 11th Circuit (Miami-Dade), 9th (Orange), 13th (Hillsborough) |
| Sections / board certifications | Leave empty (otherwise the list is incomplete) |
| Format | Excel (the only format offered) |

Fill in your name, company, address, phone and email yourself.

## Email (English)

**Subject:** Public records request — Florida Bar membership data (Lawyer Navigator AI)

Dear Membership Records team,

Please find attached a completed Public Records Request for Florida Bar Membership Data.

We are building Lawyer Navigator AI, an independent consumer service that helps people check a
lawyer's licensing status before hiring them. Every record we show links back to the lawyer's
official Florida Bar profile, and we do not use the data for mailings, marketing or solicitation.

Before we use the file, could you please confirm:

1. The fee for the attached request, and how to pay.
2. Any conditions on use of the data — in particular whether it may be used to display a lawyer's
   name, bar number, office city and good-standing status in a public verification directory that
   links to the official Bar profile.
3. Whether we may request an updated file periodically (for example quarterly), and the process for that.

We will not republish email addresses, and we will follow any conditions The Florida Bar sets.

Thank you for your help.

Kind regards,
[Your name]
[Company] · [Phone] · [Email]

## Notes
- The Bar's form says contact data "should not be construed as the attorney's consent to receive
  unsolicited communication" and that "certain unauthorized uses of this data may result in civil or
  criminal penalties". Our importer therefore does not keep email addresses (`backend/app/sources/fl_bar.py`).
- When the file arrives:
  `python -m app.sources.fl_bar --file FloridaBar.xlsx --received YYYY-MM-DD --out data/fl.json`
