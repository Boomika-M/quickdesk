# QuickDesk API: curl commands

Every endpoint from Section 6.4 of the project PDF, tested with curl against the
running API. Each command shows the status code I got back.

## Before you start

1. Start the API from the `backend` folder (see README):
   `python -m uvicorn app.main:create_app --factory --reload`
2. Open a **Git Bash** terminal (in PowerShell, `curl` is a different command).
3. Set the address and get a token for each user. Every sample user has the same
   fake demo password (see README).

```bash
B=http://127.0.0.1:8000/api
J='Content-Type: application/json'
PASSWORD='<the demo password from the README>'

login() {
  curl -s -X POST $B/auth/login -H "$J" \
    -d "{\"email\":\"$1@brightway.example\",\"password\":\"$PASSWORD\"}" \
    | sed -E 's/.*"token":"([^"]+)".*/\1/'
}

DEV=$(login dev)        # employee
ASHA=$(login asha)      # employee
MEENA=$(login meena)    # employee
KIRAN=$(login kiran)    # agent
NISHA=$(login nisha)    # admin
```

Tip: the same endpoints can also be tried in the browser at
http://127.0.0.1:8000/docs (FastAPI's built-in page).

## Login and tokens

```bash
# 200: token and user
curl -X POST $B/auth/login -H "$J" \
  -d "{\"email\":\"kiran@brightway.example\",\"password\":\"$PASSWORD\"}"
# {"token":"<token>","user":{"id":12,"name":"Kiran","email":"kiran@brightway.example","role":"agent"}}

# 401: wrong password (also written to the log as a failed login, without the password)
curl -X POST $B/auth/login -H "$J" \
  -d '{"email":"dev@brightway.example","password":"wrong"}'
# {"error":{"code":"UNAUTHORIZED","message":"Wrong email or password"}}

# 401: no token
curl $B/tickets
# {"error":{"code":"UNAUTHORIZED","message":"Missing token. Log in first"}}

# 200: who am I (used by React after a page reload)
curl $B/auth/me -H "Authorization: Bearer $DEV"
```

## Tickets

```bash
# 201: create a ticket (the PDF example)
curl -X POST $B/tickets -H "$J" -H "Authorization: Bearer $DEV" \
  -d '{"title":"Keyboard keys stuck","description":"Several keys on my laptop keyboard stick when typing.","category_id":4,"priority":"Medium"}'
# {"id":7,...,"priority":"Medium","status":"Open",...,"created_at":"2026-12-22T15:00:05",...}

# 422: title too short
curl -X POST $B/tickets -H "$J" -H "Authorization: Bearer $DEV" \
  -d '{"title":"Hi","description":"Several keys on my laptop keyboard stick when typing.","category_id":4}'
# {"error":{"code":"VALIDATION_ERROR","message":"title must be at least 5 characters"}}

# 409: same title again within 24 hours (capitals and spaces are ignored)
curl -X POST $B/tickets -H "$J" -H "Authorization: Bearer $DEV" \
  -d '{"title":"  keyboard KEYS stuck ","description":"Several keys on my laptop keyboard stick when typing.","category_id":4}'
# {"error":{"code":"DUPLICATE_TICKET","message":"Possible duplicate of ticket 7"}}

# 200: list with filters (status, priority, q) and sort (newest, oldest, priority)
curl "$B/tickets?status=Open&sort=priority" -H "Authorization: Bearer $KIRAN"
# ids in order: 5 (Critical), 1 (High), 7 (Medium), 3 (Low)

# 200: an employee only gets their own tickets
curl $B/tickets -H "Authorization: Bearer $DEV"

# 200: detail with comments
curl $B/tickets/5 -H "Authorization: Bearer $KIRAN"

# 404: no such ticket
curl $B/tickets/999 -H "Authorization: Bearer $KIRAN"
# {"error":{"code":"NOT_FOUND","message":"Ticket 999 not found"}}

# 403: an employee tries to change a status (the PDF example)
curl -X PATCH $B/tickets/3 -H "$J" -H "Authorization: Bearer $MEENA" \
  -d '{"status":"Resolved"}'
# {"error":{"code":"FORBIDDEN","message":"Only agents can change status"}}

# 409: a move that is not allowed (Open straight to Closed)
curl -X PATCH $B/tickets/3 -H "$J" -H "Authorization: Bearer $KIRAN" \
  -d '{"status":"Closed"}'
# {"error":{"code":"INVALID_TRANSITION","message":"Cannot change status from Open to Closed"}}

# 201: add a comment
curl -X POST $B/tickets/5/comments -H "$J" -H "Authorization: Bearer $DEV" \
  -d '{"body":"Still failing after a restart."}'

# 200: history timeline from the linked list (ticket 2 belongs to Asha)
curl $B/tickets/2/history -H "Authorization: Bearer $ASHA"
# "timeline":"Created by Asha -> Assigned to Latha -> Status Open to InProgress -> end"
```

## Agent area

```bash
# 200: next ticket from the priority queue
curl $B/agent/next -H "Authorization: Bearer $KIRAN"
# {"ticket":{"id":5,...,"priority":"Critical",...},"waiting":{"Critical":1,"High":1,"Medium":1,"Low":1}}

# 200: take it: assign to me and start work (two actions on my undo stack)
curl -X PATCH $B/tickets/5 -H "$J" -H "Authorization: Bearer $KIRAN" \
  -d '{"assignee_id":12,"status":"InProgress"}'

# 200: my undo stack, oldest first
curl $B/agent/actions -H "Authorization: Bearer $KIRAN"

# 200: undo the latest action (ticket 5 goes back to Open)
curl -X POST $B/agent/undo -H "Authorization: Bearer $KIRAN"
# {"undone":{"kind":"status",...,"text":"status T5: Open -> InProgress"},"ticket":{...,"status":"Open",...}}

# 200: agents a ticket can be assigned to
curl $B/agents -H "Authorization: Bearer $KIRAN"
```

## Categories and reports

```bash
# 200: recursive category tree
curl $B/categories/tree -H "Authorization: Bearer $DEV"
# [{"id":1,"name":"Network","children":[]},{"id":2,"name":"Hardware","children":[{"id":4,"name":"Laptop",...

# 201: admin adds a category
curl -X POST $B/categories -H "$J" -H "Authorization: Bearer $NISHA" \
  -d '{"name":"Monitor","parent_id":2}'

# 200: report for the admin (403 for anyone else)
curl $B/reports/summary -H "Authorization: Bearer $NISHA"
# {"total_tickets":7,"by_status":{"Open":4,"InProgress":1,"Resolved":2},
#  "avg_resolution_hours":{"Hardware":24.0,"Software":20.0},
#  "workload":{"Kiran":3,"Latha":2},"by_category":{...}}
```
