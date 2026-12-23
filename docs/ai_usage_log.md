AI USAGE AND REVIEW LOG

Rule followed: AI output is a draft. Every entry records what I checked and what I corrected. No secrets are pasted into any AI tool.

ENTRY 1
Date: Dec 12
Task: Plan review
Prompt (summary): Asked the AI to read the project PDF and review my plan for gaps.
AI output (summary): Mapped each requirement to a stage and pointed out that sample tickets must use the top-level categories Network, Hardware and Software so that Q3 gives Hardware 24.0 and Software 20.0.
What I checked: Compared the advice with Section 5.2 (Q3) and the sample table in Section 6.1 of the PDF.
Defect found and fix: Advice was correct. Decided to load Network, Hardware and Software as top-level rows in sample_data.sql and add the tree sub-categories separately.

ENTRY 2
Date: Dec 12
Task: Project location
Prompt (summary): Asked where to keep the repo.
AI output (summary): Suggested moving the project out of OneDrive to avoid sync problems
What I checked: Checked it against that the work should stays in OneDrive.
Defect found and fix: Did not follow the advice because of the rule to store everything in OneDrive. Kept .env, node_modules and venv in .gitignore and will keep only fake data in the project.

ENTRY 3
Date: Dec 17
Task: Git identity
Prompt (summary): Asked for the commands to make the first commits on a feature branch.
AI output (summary): Gave the commit commands.
What I checked: Read the Git warning after my user stories commit and checked the author with git log.
Defect found and fix: Git had created an author name and email from my computer name. Set my real name and email with git config and ran git commit --amend --reset-author. Verified with git log --format.

ENTRY 4
Date: Dec 17
Task: pip install failure
Prompt (summary): Pasted the pip error "Failed to resolve pypi.org" and asked what to do.
AI output (summary): Suggested checking ping, DNS lookup, proxy settings and the phone hotspot, and flushing the DNS cache.
What I checked: Ran ping, nslookup, a Python socket lookup and a Python urllib request to pypi.org (status 200).
Defect found and fix: The DNS flush needed administrator rights and did not solve it, and the root cause stayed unknown. The check showed Python itself could reach PyPI, so I used python -m pip install instead of pip install, and all packages installed.

ENTRY 5
Date: Dec 17
Task: Tests and import order
Prompt (summary): Asked for the User, Ticket and Notifier code with tests.
AI output (summary): Code and tests that passed.
What I checked: Ran pytest and the ruff linter after every step.
Defect found and fix: Ruff reported unsorted imports (I001) in the test file after I added new imports. Fixed with ruff check --fix and ran pytest again.

ENTRY 6
Date: Dec 18
Task: Understanding a ruff change
Prompt (summary): Pasted ruff output and asked what changed in notifiers.py.
AI output (summary): Said ruff had only added a blank line.
What I checked: Ran git diff on notifiers.py.
Defect found and fix: The diff showed blank lines had been removed, so the explanation was wrong. I restored the file with git restore, ran ruff format on all files, and committed the layout changes as a separate style commit.

ENTRY 7
Date: Dec 18
Task: Generator and summaries (P8)
Prompt (summary): Asked for stream_tickets, comprehensions and map/filter with lambda.
AI output (summary): A generator that gets batches from a fetch_batch function, so it can work before the database exists, and a summary written with map and filter.
What I checked: Compared with requirement P8 and with the Stage 1 rule "without a database". Ruff flagged C417 (map with lambda could be a list comprehension).
Defect found and fix: Not a bug but a style conflict. I kept map/filter on purpose because P8 lists them, and added a noqa comment with the reason. The generator will be connected to SQLite in Stage 3.

ENTRY 8
Date: Dec 18
Task: Linter results in two folders
Prompt (summary): Pasted ruff output run from the project root and asked why it complained about imports.
AI output (summary): Explained that ruff treated app as a third-party package from the root, and suggested a ruff.toml with src = ["backend"].
What I checked: Ran ruff check from the project root and from backend, before and after adding the file, and ran pytest.
Defect found and fix: The earlier instructions only ran ruff inside backend, so the problem was hidden. After adding ruff.toml both folders gave the same result.

ENTRY 9
Date: Dec 20
Task: Undo and the status rules (D2)
Prompt (summary): Asked for an undo stack that remembers the last 5 agent actions and reverses the latest one.
AI output (summary): Pointed out before writing code that undoing Open to InProgress needs InProgress back to Open, which requirement P4 forbids, and suggested a separate Ticket.restore_status used only by undo.
What I checked: Compared with the allowed moves in P4 and with the undo example in Section 6.3 of the PDF. Wrote tests for the example and for the case where a rejected change is not recorded.
Defect found and fix: No code defect, but the two requirements conflict, and the PDF example could not pass without a way around the transition rules. Added restore_status, kept change_status unchanged, and documented that only undo may use it.

ENTRY 10
Date: Dec 21
Task: Due time for insertion sort (D7)
Prompt (summary): Asked for insertion sort of tickets by due time.
AI output (summary): Noticed that tickets have no due time and proposed defining it as created time plus SLA hours by priority (Critical 4, High 8, Medium 24, Low 72).
What I checked: Searched the PDF. Due time appears only in D7, and the SLA timer only as a stretch goal, so the document gives no definition. Checked the sorted order of the six sample tickets by hand against the code and compared with Python sorted().
Defect found and fix: A gap in the requirement rather than a bug. Accepted the SLA definition, wrote it as my own assumption in complexity.md and the report, and noted that the hours are my choice.

ENTRY 11
Date: Dec 22
Task: Token login (Stage 4)
Prompt (summary): Asked for token login that follows Section 4.4 of the PDF.
AI output (summary): A token made of user id and expiry time, signed with HMAC-SHA256 and SECRET_KEY from .env, using only the Python standard library instead of a JWT package.
What I checked: Wrote tests for a changed user id inside the token, an expired token and a token signed with another key. Checked that SECRET_KEY is only in .env (ignored by Git) and that .env.example has a fake value.
Defect found and fix: No defect. Kept the standard-library version so there is one package less to explain, and added a check that refuses to start when SECRET_KEY is missing or shorter than 16 characters.

ENTRY 12
Date: Dec 22
Task: Validation messages (Stage 4)
Prompt (summary): Asked for input validation on the ticket form fields.
AI output (summary): Pydantic models with minimum lengths for title and description.
What I checked: Compared the error reply with the PDF example: 422 {"error": {"code": "VALIDATION_ERROR", "message": "title must be at least 5 characters"}}.
Defect found and fix: Pydantic's own message is "String should have at least 5 characters", which does not match the PDF. Added friendly_message() in app/api/errors.py that writes "title must be at least 5 characters", and a test that checks the exact reply. Also refused unknown fields so a request cannot send "role": "admin".

ENTRY 13
Date: Dec 22
Task: Role checks on the server (Stage 4)
Prompt (summary): Asked where to check roles so that hiding buttons in React is not the only protection.
AI output (summary): Use @require_role from Stage 1 on the service functions (status change, queue, undo, reports, categories) and can_do() for "own tickets only" checks.
What I checked: Section 6.4 example (employee PATCH /api/tickets/3 gives 403 "Only agents can change status"). Wrote tests that an employee cannot open another employee's ticket, an agent cannot see reports, and the ticket stays unchanged after a 403.
Defect found and fix: No defect. This also fixed a gap from my report review: the decorators were only used in tests before, now the real endpoints go through them.

ENTRY 14
Date: Dec 22
Task: Next ticket in the API (D1)
Prompt (summary): Asked how GET /api/agent/next should work with the database.
AI output (summary): Build the TicketQueue from the Open tickets only, so a ticket leaves the queue once an agent takes it (assigns it and sets InProgress).
What I checked: Compared with the D1 example in Section 6.3 (T5, T1, T2, T3). In the API, T2 is already InProgress, so the order is T5, T1, T3. The Stage 2 tests still reproduce the PDF example with the queue class itself.
Defect found and fix: A gap in the requirement rather than a bug: the PDF does not say what "taken" means in the database. Decided that Open means waiting, wrote it in the service docstring and tested it in test_next_ticket_follows_priority_then_age.

ENTRY 15
Date: Dec 22
Task: Status change and the undo stack (D2)
Prompt (summary): Asked for PATCH /api/tickets/{id} to save the status change and remember it for undo.
AI output (summary): First version wrapped the transition check and the save in one try block and removed the undo action with several nested if checks when anything failed.
What I checked: Read the code against record_status_change(): it raises InvalidTransitionError before it pushes anything, so the nested checks were not needed for that case.
Defect found and fix: The code was harder to explain than needed. Simplified it: check the move first, then save; only if the database save fails, pop the action and restore the old status. Test test_not_allowed_status_change_gives_409_and_changes_nothing checks that the status and the undo stack stay the same.

ENTRY 16
Date: Dec 22
Task: useFetch hook (R4)
Prompt (summary): Asked for a custom hook that loads data from the API with loading, error and empty states.
AI output (summary): A hook with useEffect and fetch that cancels the request with an AbortController when the path changes or the page closes, and a reload() function.
What I checked: Opened a ticket and quickly switched to another one, and checked that only the data for the current path is shown. Read the R4 requirement again, which asks for cleanup of effects. Ran npx oxlint.
Defect found and fix: oxlint warned about setting state at the start of the effect (BUG 11). Changed the hook to work out loading from the request key instead of storing it.

ENTRY 17
Date: Dec 22
Task: Protected routes (R2)
Prompt (summary): Asked how to block pages by role in React.
AI output (summary): A ProtectedRoute component that sends logged-out users to /login and users with the wrong role to their own home page.
What I checked: Tried /agent as Dev and /admin/reports as Kiran in the browser, and called the API directly with Dev's token.
Defect found and fix: No defect. Wrote in the code comment that this only hides pages, and the real check is on the server (403 from @require_role), which the API tests already cover.

ENTRY 18
Date: Dec 22
Task: Token storage in the browser (Stage 5)
Prompt (summary): Asked where to keep the login token in React.
AI output (summary): Keep the token in sessionStorage, check it with GET /api/auth/me when the app starts, and remove it on logout or a 401.
What I checked: Compared with the security rules in the PDF. Reloaded the page (still logged in), closed the tab (logged out), and checked that the token is not in the URL or the server log.
Defect found and fix: No defect. sessionStorage was kept because closing the tab ends the login, which is safer than localStorage for a shared office PC.

ENTRY 19
Date: Dec 23
Task: Final review before submission (Stage 6)
Prompt (summary): Asked the AI to review the whole project against the PDF and to try requests that could break the rules.
AI output (summary): Found that a PATCH with an assignee and a not-allowed status answered 409 but kept the assignment. Also pointed out that a login with an unknown email skipped bcrypt and answered faster than a wrong password, so timing could show which emails exist.
What I checked: Repeated the PATCH in a test and saw T3 assigned after the 409. Read login() in ticket_service.py and confirmed bcrypt was not called when no user was found.
Defect found and fix: Both were real. Status moves are now checked before anything is saved (BUG 13), and an unknown email now does a bcrypt check against a throwaway hash (waste_password_check in users.py). Two new API tests and one OOP test; both API tests fail on the old code. Login rate limiting was suggested too; I left it out and listed it under known limitations.
