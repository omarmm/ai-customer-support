---
name: finish-handoff
description: Record one complete active implementation handoff in specs/project-state.md after implementation is committed, so verify-task can run without guessing.
compatibility: opencode
---

# Finish Handoff

## Preconditions

1. Run `git status --short`; the working tree must be clean. If not, stop and report.
2. Implementation is committed and pushed to its branch. Check `git ls-remote origin <branch>` matches local HEAD for the prepared commit; if not, stop and say what must be pushed.

## Procedure

1. Read the tail of `specs/project-state.md`; there must be no other open active handoff. If there is, stop.
2. Determine, from git and the approved specs only (never invent): task ID(s), approved specification references, base ref and SHA (`git merge-base HEAD origin/master`), implementation branch, prepared implementation commit SHA.
3. Append one section titled `ACTIVE HANDOFF — <task id> (<date>)` containing exactly:
   - Task ID(s); if more than one task, a line stating that the owner approved cumulative verification (quote where the approval is recorded; if it is not recorded, stop and ask the owner)
   - Approved specification reference(s)
   - Base ref / SHA
   - Implementation branch
   - Prepared implementation commit
   - Handoff status: `Prepared only. Local verify-task verification is PENDING. Nothing merged.`
   - Verification to run: focused tests, full regression, migration checks, Docker/runtime checks, each as an exact command
   - Known unrun items
4. Commit with `docs(state): record <task id> active handoff` and push to the same branch.
5. Report the branch, prepared commit, handoff commit, and the checkout command the owner should use before `/verify-task`.

## Boundaries

Do not merge, open a PR, start the next task, or run verification.
