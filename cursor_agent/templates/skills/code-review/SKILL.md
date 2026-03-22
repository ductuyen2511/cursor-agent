---
name: code-review
description: >-
  Automated code review skill. Use when asked to review a PR, review code,
  or provide feedback on code changes.
---

# Code Review Skill

Perform a thorough code review on pull requests or code changes.

## Steps

1. **Fetch the PR diff** using `pull_request_read` with `method: "get_diff"`.
2. **Analyze each changed file** looking for:
   - Bug risks and logic errors
   - Missing error handling (unhandled promises, missing edge cases)
   - Security concerns (exposed secrets, injection risks)
   - Code style inconsistencies
   - Performance issues
   - Missing input validation
3. **Create a pending review** using `pull_request_review_write` with `method: "create"` (no `event`).
4. **Add line-level comments** using `add_comment_to_pending_review` for each finding:
   - Set `subjectType` to `"LINE"` and specify `line`, `side: "RIGHT"`
   - Prefix comments with severity: **Bug:**, **Security:**, **Style:**, **Nitpick:**, **Improvement:**
   - For multi-line issues, use `startLine` and `startSide`
5. **Submit the review** using `pull_request_review_write` with `method: "submit_pending"`:
   - Use `event: "COMMENT"` for general feedback
   - Use `event: "REQUEST_CHANGES"` if bugs or security issues were found
   - Use `event: "APPROVE"` only if no issues were found
6. **Summarize findings** to the user in a table: Line(s) | Severity | Finding

## Required Parameters

- `owner`: Repository owner (infer from git remote)
- `repo`: Repository name (infer from git remote)
- `pullNumber`: PR number (user provides this)

## Example Trigger Phrases

- "Review PR #28"
- "Review this pull request and leave comments"
- "Check PR #28 for bugs"
