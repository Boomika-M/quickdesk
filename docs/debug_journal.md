DEBUG JOURNAL

Each entry has: symptom, cause, fix and how I checked it.

BUG 1: pip could not reach the package website
Date: Dec 17 (Stage 1, setup)
Symptom: pip install pytest bcrypt ruff failed with "Failed to resolve pypi.org (getaddrinfo failed)", although ping pypi.org worked.
Cause: pip's own name lookup failed on my network while Windows and plain Python could still find the site. A Python urllib request returned status 200. I did not find the exact root cause.
Fix: Used python -m pip install instead of pip install.
How I checked it: pytest, ruff and bcrypt all ran inside the virtual environment afterwards.

BUG 2: No module named pytest
Date: Dec 17 (Stage 1)
Symptom: python -m pytest and python -m ruff both said "No module named ...".
Cause: I had opened a new terminal and the virtual environment was not active. The prompt had no (quickdesk) prefix, so python was the system Python without my packages.
Fix: Ran the Activate.ps1 script of the virtual environment and checked that the prompt shows (quickdesk).
How I checked it: The test run showed all tests passing.

BUG 3: Blank lines lost in six files
Date: Dec 18 (Stage 1)
Symptom: ruff format --check listed six files as unformatted. Functions had one blank line between them instead of two, and files had no newline at the end. Git diff also showed blank lines removed from notifiers.py.
Cause: The code lost its blank lines when it was copied into the editor. The tests still passed because layout does not change behaviour.
Fix: Restored notifiers.py with git restore, ran ruff format on the project, and committed the result as a separate style commit.
How I checked it: ruff format --check reported all files formatted, and 63 tests passed.

BUG 4: requirements.txt shown as binary by Git
Date: Dec 18 (found after merging the Stage 1 pull request)
Symptom: Git listed backend/requirements.txt as "Bin 0 -> 260 bytes", so the package list showed up as a binary file and could not be read on GitHub.
Cause: I created the file with pip freeze > requirements.txt in Windows PowerShell, which saves it in UTF-16 encoding. That puts a hidden zero byte after every character, so Git treats the file as binary.
Fix: Recreated it with pip freeze | Out-File -Encoding ascii, which writes plain text.
How I checked it: Format-Hex showed the hidden bytes before and normal letters after. The file size dropped, Get-Content listed the packages, and pip install -r requirements.txt said every requirement was already satisfied.

BUG 5: ruff gave different results in two folders
Date: Dec 18 (Stage 2, D1)
Symptom: python -m ruff check . passed inside the backend folder, but reported I001 (import order) in conftest.py and test_oop.py when I ran it from the project root.
Cause: From the project root ruff could not find the app folder, so it treated app as an installed library and wanted the imports arranged differently.
Fix: Added ruff.toml in the project root with src = ["backend"], and did not run ruff --fix from the root.
How I checked it: ruff check passed from both folders and all tests still passed.

BUG 6: tests saved in the wrong file
Date: Dec 20 (Stage 2, D3)
Symptom: After adding the duplicate detection tests, git status showed test_oop.py as modified and test_dsa.py unchanged, and my commit had only the two code files.
Cause: I pasted the new tests into test_oop.py instead of test_dsa.py. The two file names look alike.
Fix: Restored test_oop.py with git restore, pasted the tests into test_dsa.py and committed them as a separate test commit.
How I checked it: git status showed only test_dsa.py modified, and the test count went up as expected.

BUG 7: New test import broke an old test
Date: Dec 22 (Stage 4, database writes)
Symptom: After importing insert_ticket from app/db/writes.py into test_sql.py, ruff reported F811 (redefinition) and two new tests failed with "insert_ticket() takes 1 positional argument but 7 were given". After renaming the calls, an older test (test_resolved_time_cannot_be_before_created_time) failed too.
Cause: test_sql.py already had its own helper called insert_ticket, so the import was hidden by the helper. The rename was done with a search and replace that also matched a call inside the older test.
Fix: Imported the new function under another name (insert_ticket as save_new_ticket) and put the older test's call back to the helper.
How I checked it: git diff showed only added lines in test_sql.py and no changed old lines, ruff check passed and all 212 tests passed.

BUG 8: ruff B008 on FastAPI dependencies
Date: Dec 22 (Stage 4, token check)
Symptom: ruff check reported B008 "Do not perform function call Depends in parameter defaults" in app/api/dependencies.py.
Cause: I wrote the dependencies in the older FastAPI style, credentials = Depends(bearer), as a default value.
Fix: Switched to the Annotated style that FastAPI recommends, and added short names (Connection, CurrentUser, State) so every endpoint uses the same form.
How I checked it: ruff check passed, and the API tests for 401 (no token, changed token) still passed.

BUG 9: Broken JSON gave 422 instead of 400
Date: Dec 22 (Stage 4, error format)
Symptom: Sending "{bad" as the body of POST /api/tickets returned 422 "Input should be a valid dictionary" instead of 400 BAD_REQUEST.
Cause: My test request had no Content-Type: application/json header, so FastAPI did not try to read the body as JSON and only reported a wrong type. With the header, FastAPI reports json_invalid, which my handler turns into 400.
Fix: Kept the handler and made the test send the Content-Type header, like a real browser or curl request with -H "Content-Type: application/json".
How I checked it: test_body_that_is_not_json_gives_400 passes and returns {"error": {"code": "BAD_REQUEST", ...}}.

BUG 10: Warning on every API test run
Date: Dec 22 (Stage 4, API tests)
Symptom: pytest printed "StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead".
Cause: The installed Starlette version expects the newer httpx2 package for its test client.
Fix: Installed httpx2 and added it (with httpcore2 and truststore) to requirements.txt.
How I checked it: The full test run showed 248 passed with no warnings.

BUG 11: oxlint warnings in useFetch and two page files
Date: Dec 22 (Stage 5, React)
Symptom: npx oxlint reported "set-state-in-effect" in hooks/useFetch.js, and "only-export-components" in the files that exported homeFor and validateTicket next to the page components.
Cause: useFetch called setLoading(true) at the start of the effect, which makes an extra render. Exporting plain functions from a component file stops Vite fast refresh from working for that file.
Fix: useFetch now works out loading from the request key (path plus reload count) instead of storing it. Moved homeFor to utils/roles.js and stopped exporting validateTicket.
How I checked it: npx oxlint showed no warnings, npx vite build passed, and the loading spinner still shows when the list reloads.

BUG 12: Undo message disappeared on the agent dashboard
Date: Dec 22 (Stage 5, agent dashboard)
Symptom: After clicking "Undo last action" the green "Undone: ..." message flashed and was gone.
Cause: The shared run() helper set the message inside the undo function and then cleared it again with setMessage('') after the request.
Fix: Each action now returns its message text, and run() shows the returned text after the request succeeds.
How I checked it: Logged in as Kiran, took T5, clicked undo. The message "Undone: status T5: Open -> InProgress" stayed and only "assign T5: None -> 12" was left in the undo list.

BUG 13: Refused status change still saved the assignment
Date: Dec 23 (Stage 6, final review)
Symptom: PATCH /api/tickets/3 with {"assignee_id": 13, "status": "Resolved"} answered 409 "Cannot change status from Open to Resolved", but opening T3 afterwards showed Latha as the assignee.
Cause: update_ticket() saved the assignment in its own transaction first and only checked the status move afterwards, so the 409 came after the assignment was already committed.
Fix: Added Ticket.check_transition(), which raises without changing anything, and update_ticket() now calls it before any save. change_status() uses the same check, so the rule is written once.
How I checked it: New test test_assign_with_not_allowed_status_saves_nothing fails on the old code and passes now (T3 stays Open with no assignee and the undo stack is empty). Full run: 251 passed.
