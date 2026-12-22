# Client reviews of lawyers

Section "Reviews" in the app (smartlawyernavigator.com/demo/#reviews), in all 14 site languages.

## Rules built into the form
- A review must name the lawyer and the month and year the person worked with them; it can't be sent without both.
- Rating 1-5, text of at least 30 characters, optional display name (else "Anonymous"), optional email (never published).
- The reviewer ticks three boxes: worked with this lawyer themselves; not paid or related; agrees to the review rules.
- The list starts empty: no sample or made-up reviews (FTC rule on fake reviews, 16 CFR Part 465). Reviews are never copied from Google, Avvo or Yelp.
- Positive and negative reviews are published alike; a review is removed only if it breaks the rules.
- Each published review has a "Report" button and a "Reply as the lawyer" form; replies are checked before they appear.

## How reviews arrive
`REVIEW_ENDPOINT` in demo/app.js points to FormSubmit's AJAX endpoint for the owner's mailbox (address assembled at run time,
not shown on the page). Reviews, reports and lawyer replies arrive there by email; nothing is published automatically.
FormSubmit sends one activation email to that mailbox on the first submission; until the owner clicks it, nothing is delivered.
Set `REVIEW_ENDPOINT = ""` to switch the form back to "We start accepting reviews very soon".

## Moderation
1. A review arrives by email.
2. If it follows the rules, add it to `demo/reviews.js` (`window.REVIEWS`), e.g.
   `{"id": "r-2027-001", "lawyer": "Full Name", "state": "NY", "date": "2026-11", "case": "immigration", "stars": 4, "text": "...", "name": "Maria K.", "published": "2027-01-05", "reply": null}`
   Never publish the reviewer's email. A lawyer's checked reply goes in `"reply": {"text": "...", "date": "..."}`.
3. Commit; the site updates in a few minutes.
