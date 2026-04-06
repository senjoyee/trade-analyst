---
description: "Use when completing any coding task in this workspace where edits were made. Enforce final git workflow: stage intended changes, write a concise descriptive commit message, commit, and push to remote."
name: "Task Completion Git Workflow"
applyTo: "**"
---
# Task Completion Git Workflow

- At the end of every completed task with file changes, stage all intended changes.
- Write a concise, descriptive commit message based on the work done.
- Commit the staged changes.
- Push the commit to the remote repository.
- Verify only task-relevant files are staged before committing.
- If there are no changes, do not create an empty commit.
- If push fails due to authentication, permissions, or branch protection, report the failure and required user action.
- Do not skip this workflow unless the user explicitly says not to commit or push.
