# Gharly

Gharly connects households with local service partners. A customer chooses a service and time, staff assigns an eligible partner, and the customer controls when the job starts and ends using two separate codes.

## Run on Linux

Use Python 3.12 with venv and Bash. From the repository root run `./run.sh --demo`. For a clean setup without fictional accounts use `./run.sh`. The script creates a virtual environment on first run, generates a local secret in backend/.env, migrates SQLite and seeds an empty catalog. Ctrl+C stops both servers. Existing demo users are preserved.

Open [the home page](http://127.0.0.1:5500). The [service API](http://127.0.0.1:8000/api/v1/services/) returns JSON. Use separate browser profiles for simultaneous roles because tokens live in localStorage. Select password login and use `LocalDemo42!` for these fictional accounts only.

| Role | Login | Walkthrough |
| --- | --- | --- |
| [Customer](http://127.0.0.1:5500/pages/login.html) | 9000000001 | Select a service, duration, saved address and a future slot at 10 AM. Confirm and open My Bookings → View. |
| [Admin](http://127.0.0.1:5500/pages/admin-login.html) | 9000000003 | Assign Dev. The demo partner covers Bahadurgarh 124507 daily from 07:00 to 21:00. |
| [Partner](http://127.0.0.1:5500/pages/partner-login.html) | 9000000002 | Accept, then enter the customer's start code. Enter the separate end code when the work finishes. |

Refresh the customer details after acceptance and again after the job starts to see the relevant code. Refresh after completion to rate the service. To onboard a new partner, register, log in, submit simulated KYC, then have an admin verify and approve. Add services, area and weekly hours in the partner dashboard.

## Project ka flow

- **Frontend** — HTML, CSS aur vanilla JavaScript. `index.html` se catalog khulta hai. `pages/` mein login, service details, address, date/time, confirmation aur history hain. `js/api.js` JWT bhejta hai aur token refresh karta hai. `js/auth.js` role ke hisaab se dashboard kholta hai. `js/operations.js` staff aur partner actions handle karta hai.
- **API** — Django REST Framework ke routes `backend/config/urls.py` mein hain. Har module ki urls.py request ko view tak bhejti hai. Serializer data validate karta hai aur Django ORM database update karta hai. Permissions server par check hoti hain.
- **accounts** — Phone login, development OTP, JWT, customer profile aur saved addresses. Ek customer ke multiple addresses ho sakte hain.
- **services** — 13 services aur har service ke 1 aur 2 hour options. Price aur end time server duration se calculate karta hai.
- **partners** — Profile, KYC review, approval, services, city, PIN aur weekly availability. Matching ke liye verified aur approved partner, same service, matching area aur poora free time slot chahiye.
- **bookings** — Customer, address, service aur duration ko ek booking link karti hai. Booking ID aur assignment ID alag hain. Admin booking ID se assign karta hai. Partner assignment ID se action leta hai. Status history audit ke liye store hoti hai.
- **notifications** — Assignment, acceptance, cancellation, rescheduling, start, completion aur review par in-app updates milte hain.
- **reviews** — Completed booking ka owner ek baar 1–5 stars de sakta hai. Partner ka average rating update hota hai.
- **payments** — Payment aur payout database models aur customer payment list hain. Live payment collection, refunds aur payout processing pending hain.

## Main API calls

Endpoints below are relative to `/api/v1/`. Authenticated requests send `Authorization: Bearer <access>`.

| Stage | Request |
| --- | --- |
| Sign in | POST accounts/login/ or accounts/send-otp/ then accounts/verify-otp/ |
| Catalog and addresses | GET services/ and GET or POST accounts/addresses/ |
| Book | POST bookings/ → PENDING |
| Match | GET bookings/operations/ then POST bookings/{id}/assign/ → ASSIGNED |
| Accept | PUT bookings/assignments/{assignment_id}/action/ → CONFIRMED |
| Start and finish | PUT bookings/assignments/{assignment_id}/start/ → IN_PROGRESS then complete/ → COMPLETED |
| Change plans | PUT bookings/{id}/cancel/ or reschedule/ |
| Feedback | POST reviews/create/ |

Rescheduling checks availability, closes the previous assignment and returns the booking to PENDING. An admin must assign it again.

## Verification and limits

From `backend/` run `venv/bin/python manage.py check` and `venv/bin/python manage.py test` with local SQLite. Tests use a separate database.

This is a local MVP. The two dashboard.html files are the live staff and partner entry points. Other standalone admin and partner screens include older prototype reports, earnings and settings. Login OTP is returned in debug mode and disabled otherwise. KYC is simulated. Use fictional data only. Before deployment connect SMS, identity verification and payments, harden session storage and rate limits, test simultaneous assignments, and configure production hosts, HTTPS and secrets. Keep demo users and debug settings off public servers.

## Hosted test environment

[Open Gharly](https://gharly-behl29-0kpw.onrender.com/) on Render. Use **fictional test data only**. The free PostgreSQL database expires after 30 days. Free web instances sleep after 15 idle minutes. See [Render Free limits](https://render.com/docs/free). This is a separate database from the local demo.

Register a new customer and partner. Sign in as a partner, submit simulated verification, then use the staff dashboard to verify and approve. The first deployment creates staff login 9000000003 with the generated GHARLY_STAFF_PASSWORD from the Render service environment. The local demo password does not apply. Changing that environment variable alone does not reset an existing staff account.

Render builds with build.sh and starts Gunicorn after migrations, catalog initialization and staff setup. WhiteNoise serves the frontend alongside the API. Only the two dashboard entry points are supported for partner and staff operations. SMS login stays disabled in hosting.

## Browser checks

Use a disposable SQLite database, never the deployed service. The following commands assume dependencies from backend/requirements.txt are installed. Run in a separate shell from the repository root.

```bash
export DATABASE_URL="sqlite:///$(mktemp -d)/qa.sqlite3"
export SECRET_KEY="$(python3 -c 'import secrets;print(secrets.token_urlsafe(48))')"
export DEBUG=True
py=backend/venv/bin/python
$py backend/manage.py migrate
$py backend/manage.py seed_services
$py backend/manage.py demo
$py backend/manage.py collectstatic --noinput
DEBUG=False $py -m gunicorn --chdir backend config.wsgi --bind 127.0.0.1:8091
```

In another terminal run `npm install --no-save --package-lock=false playwright`, `npx playwright install chromium`, then `node tests/browser.mjs`. The script checks registration, simulated verification, approval, profile persistence and mobile layout. It creates fictional users. Stop the temporary server with Ctrl+C.
