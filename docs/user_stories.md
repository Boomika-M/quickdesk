# QuickDesk User Stories

Format: As a <role>, I want <goal> so that <reason>.
AC = acceptance criteria (what must be true for the story to be done).

## US1: Login

As an employee, I want to log in with my email and password so that I can raise and track my tickets.

- AC1: Correct credentials return a token and my role.
- AC2: Wrong credentials return 401 and the failed attempt is logged.
- AC3: Passwords are never stored or logged in plain text.

## US2: Raise a ticket

As an employee, I want to raise a ticket with a title, description, category and priority so that IT knows my problem.

- AC1: Title is at least 5 characters, description at least 20, category is required.
- AC2: A valid ticket returns 201 with status Open.
- AC3: Invalid input returns 422 in the standard error format.

## US3: Duplicate protection

As an IT manager, I want repeated tickets rejected so that agents do not waste time.

- AC1: Same requester and same title (trimmed, lower case) within 24 hours returns 409.
- AC2: The message names the original ticket id.

## US4: My tickets and history

As an employee, I want to see only my own tickets and their timeline so that I know the progress.

- AC1: The list shows only my tickets.
- AC2: The detail page shows comments and a history timeline.

## US5: Next ticket

As an agent, I want the next highest-priority ticket so that urgent problems are fixed first.

- AC1: Critical comes before High, Medium and Low.
- AC2: Within the same priority, the oldest ticket comes first.

## US6: Work a ticket

As an agent, I want to assign a ticket and change its status so that work is tracked.

- AC1: Only allowed transitions work (Open to InProgress to Resolved to Closed, or Resolved back to Open).
- AC2: A bad transition is rejected and nothing changes.
- AC3: An assignment is saved together with a history row, or not at all.

## US7: Undo

As an agent, I want to undo my last action so that I can fix a mistake quickly.

- AC1: The last 5 actions are remembered.
- AC2: Undo reverses the most recent one.

## US8: Reports

As an admin, I want ticket counts, average resolution time and workload per agent so that I can see how IT is performing.

- AC1: Only admins can open reports (others get 403).
- AC2: The numbers match the database.

## US9: Role safety

As the company, I want the server to check roles so that nobody can bypass the interface.

- AC1: An employee calling the status-change API gets 403.
