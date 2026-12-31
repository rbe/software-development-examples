# Architecture for a campsite booking program

A campsite booking program has four jobs: show what is free, take a booking, prevent two guests from getting the same pitch for the same nights, and take payment. I would build it as a small layered system.

## Components

1. **Web and API layer.** Guests search and book in a browser. Staff use a separate admin screen. Both call the same API, so the rules live in one place.
2. **Booking service.** Holds the business rules: check availability, create a booking, cancel, change dates, apply a cancellation policy.
3. **Inventory.** The pitches, their types (tent, caravan, cabin), capacity, and blocked days for maintenance.
4. **Pricing.** Seasonal rates, minimum stay, extra charges such as electricity or dogs. Kept apart so prices can change without touching booking logic.
5. **Payments.** Connects to a payment provider. Stores only a payment reference, never card data.
6. **Notifications.** Sends confirmation and reminder emails or texts from a queue, so a mail server problem does not block a booking.
7. **Database.** A relational database (for example PostgreSQL) with tables for pitches, bookings, guests, prices and payments.

## The key rule: no double booking

The main risk is two guests booking the same pitch at the same time. Handle it in the database, not only in the code:

- Store each booking as a date range (start date, end date) per pitch.
- Add a database constraint that forbids overlapping ranges for the same pitch. PostgreSQL supports this with an exclusion constraint on a date range.
- When a guest books, the database rejects the second request, and the service shows "no longer available".

Checking availability in the application first is still useful, because it gives a good message to the guest. The constraint is the final guard.

## Booking flow

1. Guest searches dates and party size. The service returns pitches that are free and fit.
2. Guest picks one. The service holds the pitch for about 10 minutes (a temporary hold) while payment runs.
3. Payment succeeds: the hold becomes a confirmed booking, and a confirmation is queued.
4. Payment fails or the hold expires: the pitch is released.

## Technology suggestion

- Backend: a web framework in one language (for example Python with FastAPI or Django, or TypeScript with Node).
- Database: PostgreSQL.
- Queue for notifications: a simple job queue (for example Redis-backed) is enough for a campsite.
- Hosting: one application server plus one database is enough. Start with a monolith with clear modules; split only when there is a real need.

## What to build first

1. Inventory and availability search with the database constraint.
2. Booking with holds and a payment integration.
3. Notifications and the admin screen.
4. Price rules and reports.

## Open questions to ask the campsite owner

- Do guests pay in full at booking or a deposit?
- How are cancellations and refunds handled?
- Are there group bookings or shared pitches?
- Is there a waiting list?
