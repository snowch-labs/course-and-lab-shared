# Repository setup

`repo-setup.sh` checks or sets the standard GitHub settings of a course,
runtime or sandbox repository in the organisation, so a new repository gets
the same settings as the existing ones. It needs only `gh` and `jq`.

```sh
repo-setup.sh check <owner/repo> --type course|runtime|shared|sandbox
repo-setup.sh apply <owner/repo> --type course|runtime|shared|sandbox [--dry-run] [--yes] [--force] [--checks a,b]
```

## Run it

1. Open a terminal that has `gh` and `jq`. A Codespaces terminal, a Copilot
   terminal or your own machine works.
2. Sign in as an organisation owner or repository admin: `gh auth login`.
   In a Codespace run `unset GITHUB_TOKEN` first, and stay in that terminal
   tab. The built-in token covers only the repository the Codespace was
   opened on.
3. Run `check` first. It changes nothing.
4. Run `apply --dry-run` and read each call.
5. Run `apply`. It asks you to type the repository name. `--yes` skips that.
   `apply` ends by running `check`.

Example for a new course:

```sh
./platform/tools/repo-setup/repo-setup.sh check <owner>/<new-course> --type course
./platform/tools/repo-setup/repo-setup.sh apply <owner>/<new-course> --type course --dry-run
./platform/tools/repo-setup/repo-setup.sh apply <owner>/<new-course> --type course
```

`check` prints one line per setting: `OK`, `DIFFERS` with what the repository
has and what the standard wants, or `CANNOT READ`. Exit status is 0 when all is
OK, 1 when something differs, 3 when the only problem is `CANNOT READ`, and 2
for a usage error.

`apply` is safe to repeat. It refuses if the existing ruleset looks like another
type, unless you pass `--force`. It never changes visibility.

## What it sets, and why

Each type has one file: `course.json`, `runtime.json`, `shared.json`, `sandbox.json`.
The `shared` type is for the shared platform repository. It has the runtime
settings, and its tag rule covers `v*`. The
ruleset bodies are in `rulesets/`. Read them to see what "standard" means.

| Setting | Course and runtime | Sandbox | Why |
| --- | --- | --- | --- |
| Merge methods | squash only | not set | One commit per pull request. |
| Delete branch on merge | on | on | No stale branches. |
| Wiki | off | off | Documents live in the repository. |
| Visibility | public (checked, never changed) | same | Course and runtime repositories stay public. |
| Secret scanning and push protection | on | on | Stops committed credentials. |
| Private vulnerability reporting | on | on | Gives reporters a private route. |
| Immutable releases | off (checked) | off | The project keeps the right to take down a retired version. |
| Workflow token | read-only, cannot approve pull requests | not set | Jobs ask for what they need. |
| Pages source | GitHub Actions | not set | The Pages deploy job publishes it. |
| `github-pages` environment | deploy from `main` only | not set | Merging to `main` is the approval to deploy. |
| Ruleset "Protect main" | pull request, threads resolved, required checks on an up-to-date branch, linear history, no force push, no delete, no create, no bypass actors | no delete, no force push | The owner merges. Nobody, bots included, bypasses. |
| Ruleset "Protect release tags" | runtime: tags `<repo>-v*` cannot be moved or deleted; shared: tags `v*` | none | A release URL stays fixed. |

Required checks come from `default_checks` in the type file: `course` for a
course, `preflight` for a runtime or the shared repository, none for a sandbox. Replace them with
`--checks course,runtime`. The check must be the name of a job in a workflow on
`main`. A check that never runs blocks every merge. All checks come from GitHub
Actions (app id 15368).

Some repositories require more than the default. Pass the full list each
time, or `check` reports a difference:

| Repository | Type | `--checks` |
|---|---|---|
| `c-foundry` | course | `course,runtime` |
| `runtime-riscv` | runtime | `preflight,qemu` |

`qemu` compares the RISC-V emulator with QEMU. The owner accepted
maintaining that emulator on the condition that this check is required.

## What needs admin

All of `apply`. `check` as a non-admin shows `CANNOT READ` for settings that
need admin (secret scanning, Actions, Pages, environments). A token that cannot
call an endpoint at all also gives `CANNOT READ`. Rulesets on a private
repository need a paid plan. On a public repository they are free.

## Manual steps

`apply` prints a numbered list at the end, each with a link to the settings
page. It lists anything the API refused (plan limit, missing permission) and
these cases:

- An empty repository has no default branch. `apply` does not create the
  branch rulesets. Push a first commit to `main`, then run `apply` again.
  The "creation" rule and the pull request rule would otherwise block that
  first push.
- A required check needs a workflow job with that name.
- A repository with another visibility is only reported.

Not set by the script, because the standard has no value for it: Dependabot
alerts and updates, Actions allow-list, fork pull request approval, custom
domain, and Pages HTTPS enforcement.

## Add a new type

1. Copy the closest type file to `<type>.json`. Set `type`, `description`,
   `default_checks`, and the settings. A setting that is absent is not checked.
   `"pages": null` means Pages is not managed.
2. Add or reuse a ruleset body in `rulesets/` and list it in `rulesets`.
   `{repo}` in a body is replaced with the repository name.
3. Add a test case in `tests/test_repo_setup.sh`.
4. Run `bash tests/test_repo_setup.sh`.

## Tests

`bash platform/tools/repo-setup/tests/test_repo_setup.sh` runs the script against
a fake `gh` (`tests/fake-gh`) and shows that `check` reports OK and DIFFERS
correctly, that `apply --dry-run` makes no write call, and that confirmation,
type mismatch and empty repositories behave as described.
