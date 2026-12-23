# QuickDesk

A small IT help desk for Brightway's staff. Employees raise tickets, agents take
them from a priority queue and work on them, and admins see reports and manage
categories.

- Backend: Python, FastAPI, SQLite (sqlite3 with ? placeholders)
- Frontend: React with Vite, React Router and CSS Modules
- Tests: pytest (251 tests), ruff for lint, oxlint for the frontend

All data in this project is made up. Every sample user has the same fake demo
password `Test@1234`, which is only for running the project locally.

## Project structure

```
quickdesk/
  backend/
    app/
      domain/     classes: tickets, users, notifiers, decorators, exceptions (Python P1-P8)
      dsa/        queue, undo stack, duplicate map, audit trail, search, sort, tree (D1-D8)
      db/         connection, queries, writes, demo scripts (S1-S5, Q1-Q10)
      services/   ticket_service.py: the rules the API uses
      api/        routes, schemas, token, error handlers
      main.py     builds the FastAPI app
    sql/          schema.sql, index.sql, sample_data.sql, queries.sql
    tests/        test_oop.py, test_dsa.py, test_sql.py, test_api.py
  frontend/
    src/          pages, components, context, hooks, reducers, api, utils
  docs/           user stories, ER diagram, sketches, complexity table,
                  curl commands, debug journal, AI usage log
  .env.example    settings to copy into .env
```

## Setup

You need Python (I used 3.15.2), Node.js (I used 26) and Git.

1. Clone the repository and open the `quickdesk` folder.
2. Create and activate a virtual environment, then install the packages:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r backend/requirements.txt
   ```

3. Copy `.env.example` to `.env` in the project root and change `SECRET_KEY` to
   a long random value (at least 16 characters). One way to make one:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   `.env` is in `.gitignore`. Never commit it.

4. Install the frontend packages:

   ```powershell
   cd frontend
   npm install
   cd ..
   ```

## Run

Use two terminals.

Terminal 1, the API (from the `backend` folder):

```powershell
cd backend
python -m app.db.setup_db          # first time only: creates quickdesk.db with sample data
python -m uvicorn app.main:create_app --factory --reload
```

The API runs on http://127.0.0.1:8000 and its built-in docs page is at
http://127.0.0.1:8000/docs. To start again from the sample data, stop the API
and run `python -m app.db.setup_db --reset`.

Terminal 2, the frontend (from the `frontend` folder):

```powershell
cd frontend
npm run dev
```

Open http://localhost:5173 and log in with one of these users (password `Test@1234`):

| User  | Email                   | Role     |
| ----- | ----------------------- | -------- |
| Dev   | dev@brightway.example   | employee |
| Asha  | asha@brightway.example  | employee |
| Meena | meena@brightway.example | employee |
| Kiran | kiran@brightway.example | agent    |
| Latha | latha@brightway.example | agent    |
| Nisha | nisha@brightway.example | admin    |

## Tests and lint

From the `backend` folder:

```powershell
python -m pytest              # 251 tests: OOP 66, DSA 67, SQL 80, API 38
python -m ruff check .
```

From the `frontend` folder:

```powershell
npm run lint
npm run build
```

The API tests use a temporary database, a fake clock and a notifier that keeps
messages in a list, so they do not touch `quickdesk.db` and give the same result
every time.

## SQL demos

From the `backend` folder:

```powershell
python -m app.db.connection         # prints every table and its columns (S1)
python -m app.db.demo_transaction   # assign_ticket that commits, and one that rolls back (S3, Q9)
python -m app.db.demo_index         # query plan and timing before and after the index (S4, Q10)
python -m app.db.demo_injection     # injection text in a search is treated as plain text (S5)
```

Queries Q1 to Q8 are in `backend/sql/queries.sql` and `backend/app/db/queries.py`,
and `tests/test_sql.py` checks their results against the sample data.

## API summary

All endpoints start with `/api`. Every one except login needs the header
`Authorization: Bearer <token>`. Errors always come back as
`{"error": {"code": "...", "message": "..."}}`.

| Method | Path                       | Who            | What it does                                    |
| ------ | -------------------------- | -------------- | ----------------------------------------------- |
| POST   | /auth/login                | anyone         | email and password in, token and user out       |
| GET    | /auth/me                   | logged in      | the user the token belongs to                   |
| GET    | /tickets                   | logged in      | list with status, priority, q and sort filters  |
| POST   | /tickets                   | employee       | create a ticket (409 if it looks like a duplicate) |
| GET    | /tickets/{id}              | owner or staff | ticket with comments                            |
| PATCH  | /tickets/{id}              | agent, admin   | change status, assignee or both                 |
| POST   | /tickets/{id}/comments     | owner or staff | add a comment                                   |
| GET    | /tickets/{id}/history      | owner or staff | timeline from the audit trail                   |
| GET    | /agent/next                | agent, admin   | next ticket from the priority queue             |
| POST   | /agent/undo                | agent, admin   | undo my latest action                           |
| GET    | /agent/actions             | agent, admin   | my last 5 actions                               |
| GET    | /agents                    | agent, admin   | agents a ticket can be assigned to              |
| GET    | /categories/tree           | logged in      | category tree                                   |
| POST   | /categories                | admin          | add a category                                  |
| GET    | /reports/summary           | admin          | counts, resolution time, workload               |

Status codes used: 200, 201, 400, 401, 403, 404, 409, 422 and 500. The full list
of curl commands with the replies I got is in `docs/api_curl.md`.

## Database design and normalization

The schema is in `backend/sql/schema.sql` and the ER diagram in
`docs/er_diagram.png`. There are six tables: departments, users, categories,
tickets, ticket_comments and ticket_history.

- **First normal form:** every column holds one value. Comments and history
  events are rows in their own tables instead of a list inside the ticket row.
- **Second normal form:** every table has a single-column primary key (`id`), so
  no column can depend on only part of the key.
- **Third normal form:** no column depends on another non-key column. A ticket
  stores `category_id`, `requester_id` and `assignee_id`, not the category name
  or the user's name, and a user stores `department_id`, not the department
  name. A name is changed in one place only.
- CHECK constraints keep role, priority and status to the allowed values and
  stop `resolved_at` from being earlier than `created_at`.
- `idx_tickets_status_priority` (in `index.sql`) speeds up the queries that look
  tickets up by status and priority, such as the agent queue.

## Design decisions

- **Service layer.** The routes only read the request and send the reply. The
  rules (who can do what, allowed status moves, duplicates, undo) are in
  `services/ticket_service.py`, using the classes from Stages 1 and 2, so the
  same rules are tested without the web layer.
- **Roles are checked on the server.** `@require_role` and `can_do()` decide what
  each user may do. React hides pages and buttons a role cannot use, but that is
  only for a cleaner screen.
- **Token.** A signed token (user id and expiry, HMAC-SHA256 with `SECRET_KEY`)
  made with the Python standard library, so no extra package is needed. It is
  valid for `TOKEN_HOURS` (8 by default). Passwords are stored as bcrypt hashes.
- **Priority queue (D1).** One deque per priority, built from the Open tickets.
  A ticket leaves the queue when an agent takes it (assigns it and sets
  InProgress). Inside a priority, tickets come out in the order they arrived.
- **Undo (D2).** Each agent has their own stack of the last 5 actions.
- **Duplicates (D3).** A dictionary keyed on the cleaned-up title (capitals and
  extra spaces ignored), filled from the last 24 hours of tickets when the API
  starts.
- **Transactions.** Every write runs inside one transaction and rolls back
  completely if any step fails.
- **Frontend.** AuthContext with a useAuth hook for the login, a useFetch hook
  with loading, error and empty states and AbortController cleanup, useReducer
  for the list filters, and CSS Modules for styles. The token is kept in
  sessionStorage, so a reload keeps you logged in and closing the tab logs you out.
- **Logging.** Requests and failed logins are logged to the console and to
  `quickdesk.log`. Passwords and tokens are never logged.

More detail on time and space for each structure is in `docs/complexity.md`.

## Known limitations

- The undo stacks and the duplicate map are kept in memory. They are cleared
  when the API restarts, and they only work with one API process.
- Notifications are written to `notifications.log` instead of being sent by email.
- SQLite allows one writer at a time, which is fine for one office but not for a
  large company.
- There is no sign-up or password reset. Users come from the sample data.
- Failed logins are logged but not rate-limited, so repeated password guesses are not blocked.
- The frontend has no automated tests. I tested it by hand in the browser.
- Due time for the insertion sort (D7) is my own assumption: created time plus
  SLA hours by priority (Critical 4, High 8, Medium 24, Low 72).

## Documents

- `docs/user_stories.md`: user stories and acceptance criteria
- `docs/er_diagram.png` and `docs/er_diagram.dbml`: ER diagram
- `docs/sketches/`: page sketches drawn before the React work
- `docs/screenshots/`: every React page, the phone layout, the loading, error
  and empty states, and the output of queries Q1 to Q8
- `docs/complexity.md`: time and space for each data structure
- `docs/api_curl.md`: curl commands for every endpoint
- `docs/debug_journal.md`: bugs I hit and how I fixed them
- `docs/ai_usage_log.md`: where I used AI and what I checked
