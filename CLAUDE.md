# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

A GitHub Skills exercise ("Introduction to GitHub") generated from the `skills/introduction-to-github` template. There is no application code, build, lint, or test suite — the repo is Markdown lesson content plus GitHub Actions workflows that drive the exercise. The learner progresses through it via an exercise issue (issue #1) where a bot ("Mona") posts each step and feedback.

## How the exercise works

The exercise is a state machine implemented across `.github/workflows/`, one workflow per step. Each workflow:

1. Finds the exercise issue via the reusable `skills/exercise-toolkit/.github/workflows/find-exercise-issue.yml`.
2. Checks the learner's work for that step.
3. Posts the next step's Markdown from `.github/steps/` as an issue comment (plus toolkit feedback templates from `skills/exercise-toolkit/markdown-templates/`, checked out at a pinned ref).
4. Runs `gh workflow disable "Step N"` / `gh workflow enable "Step N+1"` so only the current step's workflow is active.

| Workflow | Trigger | Check | Posts |
|---|---|---|---|
| `0-start-exercise.yml` | push to `main` | none (creates issue, updates README via toolkit `start-exercise.yml`) | `steps/1-create-a-branch.md` |
| `1-create-a-branch.yml` | push to `my-first-branch` | branch exists | `steps/2-commit-a-file.md` |
| `2-commit-a-file.yml` | push to `my-first-branch` | none (expects `PROFILE.md`) | `steps/3-open-a-pull-request.md` |
| `3-open-a-pull-request.yml` | PR to `main` from `my-first-branch` | title is exactly `Add my first file`, body non-empty | `steps/4-merge-your-pull-request.md` |
| `4-merge-your-pull-request.yml` | PR from `my-first-branch` merged | none | `steps/x-review.md`, then toolkit `finish-exercise.yml` |

Key implications when editing:

- Workflow `name:` values (`Step 0`…`Step 4`) are referenced by string in `gh workflow enable/disable` calls — renaming one breaks the chain.
- The branch name `my-first-branch`, file `PROFILE.md`, and PR title `Add my first file` are hard-coded in both the step Markdown and the workflow checks; keep them in sync.
- Pushing to `main` re-triggers Step 0; pushes to other branches (e.g. `claude/*`) do not trigger any step workflow.
- `README.md` is generated/overwritten by the toolkit's start/finish workflows, so manual edits to it may be replaced.
- Toolkit references are version-pinned (`@v0.4.0` for start/finish, `v0.1.0` for templates and find-issue).
