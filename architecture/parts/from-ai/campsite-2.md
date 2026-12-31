# Booking program for a campsite: suggested architecture

## Short answer

Keep it small: one web application, one database file or one managed database, one daily backup, and a printed fallback. Forty pitches and two to five users at once do not need microservices, a message queue or a cluster. The hard parts are not load. They are double bookings, nobody being on call, and a system that is still usable on a bad day.

## Who looks after it, and when

- A nephew, on Sundays. Plan for that, not for a team.
- So nothing should need attention on a weekday. Use a managed host with automatic security updates and automatic backups.
- Alerts go to an email address that more than one person reads, for example a shared inbox, not only the nephew.
- A one-page runbook covers the few things that can go wrong: restart the app, restore yesterday's backup, print the paper list, and who to call at the hosting provider.
- Do not build your own login system or your own server patching. Those are the two things a nephew on Sundays will not be able to maintain.

## How many use it at the same moment

- Normal: two people at once, the owners and maybe a helper at the desk.
- August: about five.
- That is a trivial load for any small server or managed database. Performance is not a design driver.
- The real concurrency problem is not the number of users but two people booking the same pitch for overlapping dates at the same second. Prevent it in the database, not in the screen:
  - one row per pitch and night (pitch id plus date) with a unique constraint, or an exclusion constraint on the date range per pitch;
  - the booking write runs in a transaction, and a conflict shows a clear message ("pitch 17 is already taken on those nights").
- Forty pitches times about 365 nights is roughly 15,000 rows a year. Any database handles that.

## What happens if it is down for a day

- Plan for it explicitly, since it will happen.
- Keep a paper fallback that is printed, not only stored on the computer:
  - a printed **pitch map** (the forty pitches, numbered, with the layout of the site);
  - a printed **arrivals and departures list** for the next 14 days, regenerated from the program every Sunday and on the morning of any day the program is down;
  - a paper **booking sheet** with the same columns as the program, so that bookings taken on paper can be entered afterwards and checked against the list.
- Ask the nephew (or the owners) to write down the bookings taken on paper and enter them the next day. Check the paper sheet against the program when the system is back.
- The staff reaction "a paper list and swearing" is an acceptable outcome for one day. It is not acceptable for a week. So the runbook says: if the system is down for more than a day, call the hosting provider, and if that fails, print the next 30 days.
- Do not design for high availability. Design so that a day without the program costs nothing but inconvenience, and nothing is lost.

## What must never be lost, and what must never be seen

**Must never be lost:**
- the bookings: pitch, arrival, departure, number of people, when booked, and status (booked, arrived, left, cancelled);
- the guest list per booking: who is staying on which pitch, so that "who is here with whom" can be answered;
- the prices in force on the day a booking was made, so an old booking does not change when the price list changes.

Protect these with daily backups kept in a second place, for example the provider's backup plus a weekly export to a file the owners can open on their own computer. Test a restore once a season.

**Must never be seen by outsiders:**
- guests' personal data (name, contact details, car number plates, any notes about health or children);
- payment details, if any. Do not store card numbers yourself; use the payment provider's references only;
- the login details of staff.

Collect as little personal data as the booking needs. Delete guest details after a fixed period (for example one year after departure), and say so in the privacy notice. This is also the legal requirement in most places.

## What will probably change

- **Prices.** Seasonal prices, weekend prices, discounts, extra charges for electricity or dogs. Store prices as data in a table, not as code. A price change should be a form the owners can use, not a deployment.
- **Where the data lives.** Hosting will move: a new provider, a new country, a new contract. Keep the database standard (PostgreSQL or SQLite, not a proprietary service) and keep the data export working from the first day, so that a move is a copy, not a rewrite.
- Smaller things: a new pitch type (tent, caravan, cabin), a new language, an online booking form for guests.

## What will probably stay

- **Forty pitches.** Model them as rows in a table, not as code, so a fifth-one pitch is a new row. Keep the number as the key everybody uses on the phone and on paper.
- The core shape: a pitch, a date range, a guest group, a status. Almost everything else is detail.
- The need for a paper fallback and a nephew with limited time. Design for both.

## Suggested architecture, in one picture

1. **One web application** (any mainstream framework), used from a browser on the desk computer and on a phone.
2. **One database** (PostgreSQL on a managed host, or SQLite file if one server is enough), with the constraints described above.
3. **One login**, provided by the hosting platform or a standard identity service, with two or three staff accounts.
4. **Daily backups** by the provider, plus a weekly export (CSV) that the owners keep.
5. **Printable pages**: pitch map, arrivals list, and booking sheet, generated from the same data.
6. **Monitoring**: one uptime check that emails the shared inbox.
7. **Runbook** on one page, kept with the paper list.

Alternatively, and often better for forty pitches: buy an existing campsite booking product. Build your own only if there is a need it cannot meet, such as a special pricing rule or a legal requirement for your own data location. Compare the cost of a nephew's Sundays with a subscription.

## Open points to decide with the owners

- Hosted product or own program?
- Where may the data be stored (country, provider)?
- How long are guest details kept?
- Who can change prices?
- Is online booking for guests wanted, or only staff entry?
