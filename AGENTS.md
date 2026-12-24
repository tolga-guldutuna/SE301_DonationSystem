# Donation system instructions

- The app is in `DonationSystem` and needs Django 2.0 with Python 3.6. Both are out of support: use it locally only.
- Run the tests with Docker: `sh scripts/test.sh`. They use an in-memory database and synthetic data.
- `db.sqlite3` holds account records. Never use it in tests, print its contents or add new copies.
- Set `DJANGO_SECRET_KEY` outside local development. Do not commit keys.
- NGO pages use `ngo_required` and donation pages use `donator_required`. Load a campaign for editing through `request.user.ngo_user.campaigns`.
- The Word files in `RAD Documents` and `SDD Documents` are course reports, not app sources.
