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
