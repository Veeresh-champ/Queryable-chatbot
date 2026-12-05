# Fresh deployment and data reset

Goal: production starts **empty**, with no old chats, prompts, datasets, results or sample projects,
in databases that are separate from development. The development database (`queryable_chatbot`) is
never touched, deleted or migrated.

## What makes a deployment fresh

| Item | How it is kept out of production |
|---|---|
| Old datasets (SPAN, IBM HR, e-commerce samples) | production uses a new database (`intentbot_prod_app`); import scripts are never run against it; nothing is migrated |
| Sample projects | `SEED_SAMPLE_PROJECTS=false` (default) – the API no longer creates demo projects at startup |
| Old chats, artifacts, feedback, saved questions | live in the old database only |
| Starter questions | generated from the datasets the user can read; with an empty library there are none |
| Hard-coded dataset wording in the UI and agents (SPAN, India, payroll …) | replaced with generic text; classic dashboards appear only when such a dataset exists |
| Browser leftovers | sign-out clears the app's `localStorage` keys (`qc-*`, `queryable-*`), except the theme |
| Old accounts | the new database has no users; the first admin is created with `scripts/create_user.py` |

Safety net: with `APP_ENV=production` the backend **refuses to start** when `MONGODB_DB` is a
development/test name, `SEED_SAMPLE_PROJECTS` is on or `ALLOW_SIGNUP` is on
(`backend/config.py` `production_problems`).

## Steps (any MongoDB, e.g. a new Atlas cluster or database)

1. **Choose a name** for the app database, e.g. `intentbot_prod_app`.
2. **Initialise the app database** (only creates indexes; safe to re-run; refuses dev/test names):
   ```bash
   MONGODB_URI=<uri> MONGODB_DB=intentbot_prod_app python -m scripts.init_production
   MONGODB_URI=<uri> MONGODB_DB=intentbot_prod_app python -m scripts.init_production --check
   ```
   `--check` prints the collection counts, which should all be 0.
3. **Start the backend** with `APP_ENV=production`, `MONGODB_DB=intentbot_prod_app`, `COOKIE_SECURE=true`,
   `ALLOW_SIGNUP=false`, `OPENROUTER_API_KEY`, `FRONTEND_URL`.
4. **Build the frontend** with `BACKEND_URL`.
5. **First admin:**
   `MONGODB_URI=<uri> MONGODB_DB=intentbot_prod_app python -m scripts.create_user <username> --role admin`.
6. **Verify:** dataset library empty, no conversations, no projects, Admin console → Users shows one admin.

## Resetting application data later

`scripts/reset_app_data.py` empties the application data of one database but keeps every account:

```bash
MONGODB_DB=intentbot_prod_app python -m scripts.reset_app_data                          # dry run: shows what would go
MONGODB_DB=intentbot_prod_app python -m scripts.reset_app_data --execute --confirm intentbot_prod_app
```

* Removes conversations, artifacts, ratings, saved questions, monitors, usage counters, agent query log,
  projects, catalog metadata, dataset edits/versions and **only datasets uploaded through the app**.
* Keeps users, sessions, API keys, security log and audit log. Collections that were not uploaded through
  the app are listed, never deleted.
* Dry run by default; deleting requires the database name twice; `queryable_chatbot` (development) and
  MongoDB system databases are refused outright.

This is irreversible: take an Atlas snapshot or `mongodump` first.

## Local development keeps working

Nothing above changes the development setup: `MONGODB_DB=queryable_chatbot`,
the sample-data import scripts, and `scripts/create_user.py` behave as before.
