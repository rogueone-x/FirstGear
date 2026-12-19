## Git

- Do not run any git command that changes the staging area, history, branches or remotes unless the user explicitly asks for it. This includes `git add`, `commit`, `commit --amend`, `merge`, `rebase`, `cherry-pick`, `revert`, `reset`, `stash`, `tag`, `pull` and `push`. This applies even when a skill's instructions say to commit. Permission covers only the request it was given for.
- Read-only commands such as `git status`, `git diff`, `git log` and `git show` are always fine.
- Do not add attribution to commit messages: no `Co-Authored-By`, `Authored-By`, `Signed-off-by`, "Generated with" or similar lines. Write only the message itself.

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Uses the five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
