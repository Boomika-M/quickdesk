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
