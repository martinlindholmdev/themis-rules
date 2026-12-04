# Decisions

One line per decision this repo's owner made, for a reader who wasn't
there. `tools/themis.py` and `install.py` never raise this file, and
`uninstall` never touches it.

- The two hard limits (800 lines, 100-line functions) are the only
  ceiling for `tools/themis.py`; CONTRIBUTING.md's "stays well under 600"
  wording was a stale snapshot, not a separate rule — fixed to say 800.
- `install.py` split into `install.py` (the five CLI entry points) and
  `install_plan.py` (every plan-building function and shared mechanic),
  to land the path-safety, consent and presentation fixes from the
  2026-10-01 security reviews without breaking the 800-line hard limit;
  `install.py` re-exports `install_plan`'s names so nothing that already
  imports it needs to change.
- Standing permissions for this repo: new libraries need asking first,
  nothing here is live for real people or their data, and the
  second-model reviewer is GPT-5.1 (a different model family from the
  one that builds here).
- `themis.json` names `DECISIONS.md` as the decision log, but `install.py`
  never creates that file for any repo it sets up — the log is the
  owner's to start, or not, by hand; `uninstall` never looks at it either
  way. This repo's owner started one, which is this file.
- The CI backstop (both this repo's own `.github/workflows/ci.yml` and
  the `.github/workflows/themis.yml` template `install.py` offers)
  pins every action to a commit SHA, declares `permissions: contents:
  read`, and sets `persist-credentials: false` on checkout — a workflow
  that only reads and checks has no business holding a writable token.
- The generated backstop runs the *base* commit's own copy of
  `tools/themis.py` against a `--range`, on push as well as on a pull
  request, so a change that rewrites the checker to always pass (or a
  key pushed straight to a branch) is still caught by the version that
  existed before that change.
- Every write, delete and chmod refuses any symlink component, even one
  that resolves back inside the repo, and any control character in a
  path; reads use the same rule (`read_text(root, rel)`), so a symlinked
  file or parent is treated as absent and never shown, copied or parsed.
  The checker's own `baseline_path` is confined the same way.
- `check --range` diffs two-dot, not three-dot, because CI's stand-in
  base for a branch with no earlier commit is git's empty tree, which has
  no merge-base; a brand-new-branch push therefore scans every line for
  secrets instead of running a bare size check.
- A new file `install` creates is shown in full in the plan; only the
  files whose content is byte-identical to this kit (checker, hook,
  generated workflow) are summarised with a hash.
- The Aider adapter edits `read:` only as a block list or bare scalar,
  adding AGENTS.md on its own marked line; a flow list `[a, b]` is left
  alone with a note, since its single line cannot be undone cleanly.
- The machine-mode writers and the uninstall planners live in `install.py`, the install plan-building in
  `install_plan.py`, to keep both under the 800-line limit.
- Aider's auto-commit skips git hooks without `.aider.conf.yml`'s
  `git-commit-verify: true`, so when Aider is detected (or `--agents
  aider` is passed) install creates that file, every line marked
  `# themis`, and uninstall removes the file when only those lines are
  left; otherwise install prints a note.
- Aider: an owner file is never deleted unless every line in it is
  Themis's; an owner's `git-commit-verify: false` and a symlinked
  `.aider.conf.yml` are left alone with a printed note; no Aider note is
  printed when Aider is not detected and `--agents aider` is not given.
- `install.py` binds the names it uses from `install_plan.py` explicitly
  instead of copying every name across, so a linter sees each of them.
- The size baseline never rises, for anyone. `rebaseline` only lowers
  numbers or drops entries for files that shrank under the limit or were
  deleted; it refuses, writing nothing, if it would raise a number or add an
  entry. There is no override flag and no environment variable. A file over
  the limit is split to grow. The hook and the CI range check refuse a
  commit that raises the baseline.
- Three files are vendored (`tools/themis.py`, `tools/themis_lang.py`,
  `tools/themis_scan.py`), because the 800-line limit applies to the kit's
  own checker and the readers for seven languages do not fit in one file.
- The baseline has a `lang` section for the seven languages. A new or
  raised entry is accepted only if the base commit's own version of that
  file, measured with the current code, gives at least that number. This
  is not raising the baseline: it records only what already existed, so
  no new code can be recorded as existing.
- An anonymous function block outside any function with no binding name
  counts its own lines, its span minus the function blocks inside it, each
  of which is measured too; wrapping code in callbacks does not hide it.
- A long block outside any function that is not recognised as a function
  is a note: a data table must not block a commit, and a missed shape must
  not be silent. When its header holds the language's function keyword it
  is also keyed `<unmeasured>#n` and refused like a long function.
- C and C++ are not measured for function length yet; their macro-shaped
  headers and preprocessor branches need a separate reader.
- Rule 7 now says to delete only what a read shows is a true duplicate,
  because catching the same planted bug is not proof of one, and that a
  planted bug nothing catches is a missing test. Measured on a real
  project: 37 tests offered as duplicates for catching the same planted bug
  as another test each checked something the other did not, and the planted
  bugs no test caught found 11 missing tests across two packages. No other
  rule changed; this is release v3.2, and installs of v3 and v3.1 are
  offered the upgrade.
- Direction, from the owner: Themis aims at agent-written software that is
  token-efficient to build, safe, and trustworthy enough to deploy without
  an engineer reading every line, for any coding agent. It evolves one
  release at a time from real use and from periodic research into what
  frontier labs and other harnesses do; each new check is validated against
  that research before it is built.
- Rule 2's header is now checked, on new files only: a source file added
  relative to the run's base (staged against HEAD, A...B for CI, working
  tree plus untracked for plain `check`) must open with a comment or
  docstring of at most 29 lines holding Purpose, Entry points, Invariants
  and Never change without a decision, each with a colon and real text. New
  test files were added with a one-line docstring and nothing flagged it.
  Old files are never forced, so there is no baseline; the base commit's own
  `themis.json` decides, a new owner key `header_exempt_prefixes` skips a
  prefix, and the check is skipped with a note when the base has no config.
  It proves shape, not truth. Rule 7's last sentence now ends "unless a read
  shows the change cannot alter what the owner would notice": some planted
  bugs are equivalent changes (another check always stops them first, or
  the input cannot occur), and a test for one checks nothing; the read must
  name the exact place that makes it so. This is release v3.3, and installs
  of v3, v3.1 and v3.2 are offered the upgrade.
- Rule 13 gets a gate: when `themis.json` sets a `test` command, `gate` runs it
  and fails on an error, no test count, a count below the owner's floor or too
  many skips. A repository with no `test` key is never failed, only reported
  by `status` as honour-system, because failing it would force every installed
  repository to configure one. The rule's meaning is unchanged; enforcement is
  added, as rule 2's was in v3.3.
- A fourth vendored file, `tools/themis_gate.py`, holds the gate and the git
  runner and hook lines `status` prints, because `tools/themis.py` stood one
  line under the 800-line limit. The count of vendored files in older
  entries was true when they were written.
- The command, patterns, floor, skip ceiling and ignored paths come from the
  base commit's `themis.json`, like the header check, so a change cannot edit
  its own gate. Lowering the floor is the owner's own commit on the base
  branch (`gate --lower N --reason`, which also writes a decision-log line); a
  change that deletes tests under rule 7 therefore fails until the floor was
  lowered first. There is no override flag and no environment variable.
- A gate pass is bound to a commit by tree, not by HEAD alone: the tracked
  working tree and index must equal the committed tree before the run and
  again after it, so a setup step or the test command that changes tracked
  source cannot earn a pass attached to a commit that lacks the change.
  Generated files the tests need go in the owner's `ignore_paths`.
- The gate runs in its own workflow, `themis-gate.yml`, written once when a test
  command is set and never overwritten, because the owner must add the
  toolchain steps their tests need to it and a regenerated file would delete
  them; an upgrade that would change the template prints the difference.
  `themis.yml` stays wholly Themis's. A base checker older than v3.4 has no
  gate and the step is skipped, so the upgrade change is not held.
- The pre-push hook is on by default once a test command is set, and active
  where git reads `tools/hooks`; a hook manager gets a printed line, not an
  adapter. CI is the authority, a local receipt is only evidence and a cache.
  `status` drops the word "blocking": it prints the hook, the workflow wiring
  and the gate as facts and says plainly that a required check, branch
  protection and trigger coverage are not verified.
- Runner presets exist only for unittest, pytest and cargo, each checked
  against output captured from the real runner; Jest and Vitest have none,
  because no machine used for this release could capture their output, and
  need a `count_pattern`.
- This is release v3.4, and installs of v3 to v3.3 are offered the upgrade.
- The pre-push hook is created when absent and never replaced once it differs
  (the owner may have added checks to it); a timeout kills the test command's
  whole process group, since a descendant left running could keep editing the
  checkout; and pytest's xfailed counts as skipped, because `xfail(run=False)`
  reports xfailed without running the body and nothing in the summary
  distinguishes it. unittest's expected failures and cargo's `should_panic`
  tests run their bodies, so they still count as run.
- Themis gates its own changes: `themis.json` sets the acceptance gate's
  command to `python3 -m unittest discover -s tests`, with the floor at the
  181 tests the first green run counted, so its own status no longer reports
  honour-system tests. The gate workflow is the unmodified template, because
  the suite needs only the Python standard library.
- The pre-push hook refuses, before any test runs, a push of any commit whose
  tree differs from the checked-out commit's, because the gate tests only the
  checked-out tree and `git push origin other` would otherwise publish an
  untested commit; install still never replaces an edited hook, so an owner
  with the older template refreshes it by hand (docs/install.md).
- The suite passes on Windows without weaker checks: the pre-push hook's
  executable bit is asserted on POSIX and, where file systems carry none, the
  hook is asserted to start with a shebang line, which is how Git for Windows
  runs it; the linear-time scanner tests compare the cost of a small and a
  large input (a ratio between the linear and quadratic expectation, best of
  three runs) instead of absolute seconds, so a slow shared runner cannot fail
  them and a quadratic scanner still does.
- This is release v3.5, and installs of v3 to v3.4 are offered the upgrade;
  an existing pre-push hook or gate workflow is not replaced, and
  docs/install.md gives the manual refresh.
- The gate workflow runs on `merge_group` too: BASE is the event's
  `merge_group.base_sha` and HEAD its `merge_group.head_sha`, and an event
  with no base SHA fails the job instead of falling back to the empty tree,
  because a queue entry judged against nothing would pass unchecked. The
  `themis` workflow carries the `merge_group` trigger too, because install
  replaces that file on upgrade and a line an owner added would be lost.
- The pre-push hook gates only a push whose destination is a protected
  branch, `test.pre_push_branches` (default main and master), read from HEAD
  and from the destination's current commit, so a feature-branch push runs
  nothing and the full suite stands at the merge into main, where CI is the
  authority. The pushed-tree check holds for every gated ref.
- Install writes the pre-push hook only when no CI runs the gate (no GitHub
  remote, or no workflow running the gate, counting the gate workflow the
  same install writes) or the owner passes `--pre-push`; otherwise it prints
  why, because a repository with CI does not need every push held locally.
- `test.docs_only` globs let a protected-branch push reuse the last local run
  when every path changed since its tree is a regular file at a listed path;
  a gitlink, symlink, mode change, an unlisted path, a git error, a receipt
  under another command or another list, or none, runs the full gate. CI
  ignores the list.
- `test.quick` is an owner-set fast command; install prints, never writes, a
  Claude Code `Stop` hook and a Codex `notify` line that run it when an agent
  finishes, and adds no install flag for it, because agent configuration
  belongs to the owner.
- A receipt carries a hash of every setting that affects judgment (command,
  patterns, floor, skip ceiling, timeout, `ignore_paths`, protected branches,
  the `docs_only` list), and a documents-only reuse needs the same hash and
  no change to `themis.json` itself, because a broad list such as `*.json`
  could otherwise let a raised floor pass on the old counts.
- v3.5.1: the pre-push gate judges a push to a protected branch by the test
  settings at the destination's current commit (the sha git hands the hook),
  and uses HEAD's only for a new branch, so a push cannot delete, weaken or
  edit its own gate. A branch update whose current commit this clone lacks is
  refused with a request to fetch, before protection is decided; a stale
  remote-tracking ref never stands in for it.
- v3.5.2: a `functions` baseline entry may move with a Python function moved
  unchanged to another file in the same change, so a file can be split
  without rewriting its long functions; the text must match exactly (common
  indentation and trailing whitespace aside), the old file must no longer
  define it, and each old entry pays once. `lang` entries do not move.
- `tools/themis.py` removes its own folder from `sys.path` before its first
  standard-library import and carries no `from __future__` line (that line
  imports a module too), so a target-authored `tools/json.py` or similar can
  no longer run under the hook, CI or a direct run. The file was at the
  800-line limit, so `safe_rel_path` and `PathEscapesRepo` moved unchanged
  to `themis_gate.py` (which already receives that function) and are
  re-exported. Not a version bump: no check, rule or output changes.

- v3.5.3 (2026-10-13): release of the sys.path fix above; the four checker files changed, so installed repositories update with `install.py install`.
- An upgrade install changes only what the owner expects and names what it
  writes: a `tools/hooks/pre-commit` that differs from the release's is left
  as it is with the call line printed, exactly like a differing pre-push
  hook, because a project check the owner added there was silently dropped
  once; a repository that already has `themis.json` gets no workflow file it
  lacks unless `--workflows` is passed (a `--test-command` passed now still
  brings its gate workflow), while an existing `themis.yml` is still
  replaced and a fresh install writes both as before; by the same rule a
  missing `tools/hooks/pre-push` is added only on a fresh install, with
  `--pre-push` or with `--test-command`, and an upgrade whose gate would
  then run nowhere locally gets one note saying so; and the plan opens
  with, and the run ends with, one line naming every path written, the
  baseline included, so an upgrade note can be true. No version bump.

- v3.5.4 (2026-10-13): release of the upgrade-install fixes above (edited pre-commit kept, nothing added unasked on an upgrade, every written path named).

- `test.docs_quick` (v3.6): a pre-push list of globs for documents that tests
  read, so a push of only those runs `test.quick` in place of the suite. It
  needs a receipt from a full run under the same settings, judges exit status
  and timeout only, writes no receipt, and never applies in CI, which runs the
  full suite. `docs_only` wins when a path is in both lists. The checker's
  `settings` hash gains `quick` and the list only when the list is set, so
  existing receipts stay valid.
- The documentation budget (v3.6) is opt-in through a `docs` key: caps on
  named instruction documents, a total, and an optional dead-local-link check.
  Its code is in a new optional file, `tools/themis_review.py`, which
  `themis.py` loads if present and `gate` never loads, because an owner-owned
  `themis-gate.yml` copies only the four older checker files and an upgrade must
  not break it. With the file absent, a feature that was switched on fails
  closed and nothing else changes. `SECRET_PATTERNS`, `ALLOW_MARKER` and
  `secret_hits` moved unchanged to `themis_scan.py` to keep `themis.py` under
  800 lines.
- A `docs` baseline entry is accepted only when the base commit's tree
  measures at least that number (as for `lang`) and the change's own tree
  measures no more, so existing debt can be recorded in the commit that
  enables the budget and neither new debt nor growth beside the record can.
  `rebaseline` seeds entries from HEAD's committed content when the config has
  a `docs` key; install and upgrade seed nothing.
- The test tamper tripwire (v3.6) lists what a change removed from test files:
  a deleted file, lost literals, added skip markers, removed test functions and
  a falling assertion count. Default mode is `note`; `block` fails only the
  first three, because removed functions and fewer assertions are what a
  lossless rewrite into a table produces. A lost literal is reported by place,
  kind and count, never by value or hash, since it may be a committed credential
  and SECURITY.md promises matched text is never printed. The `allow` list is
  read from the base config only, so neither a same-commit edit nor a
  decision-log line excuses a change. It lists and does not judge adequacy.
- A dead link is reported by file and line, never by its target, because a
  link query or fragment may hold a credential and a diagnostic must not copy
  it into a log. A `docs` allowance is measured under the base commit's `docs`
  settings when it has any; the settings a change proposes are used only for
  the adoption commit, so a same-change edit of the named documents cannot
  inflate an allowance that is then spent against the base set.

- v3.6.0 (2026-10-30): release of the test.docs_quick quick tier, the opt-in documentation budget and the opt-in test tamper tripwire; the optional `tools/themis_review.py` is new, so installed repositories update with `install.py install`, and an owner-owned `themis-gate.yml` needs no change.
- The three v3.6 features were planned and reviewed by a different model family before they were built, and the built diff was reviewed by that family again.

- v3.6.1 (2026-11-01): the gate runs the test command without the variables git exports to a hook to locate a repository (git's own `git rev-parse --local-env-vars`, as githooks(5) advises for a foreign repository), because a test that ran `git -C <tmp> init` or `config` was redirected to the repository being pushed by the inherited `GIT_DIR`. If git's list cannot be read, the gate fails instead of running the command unisolated. The gate's own git calls keep the inherited variables on purpose. `themis_gate.py` changed, so installed repositories update with `install.py install`; no new file, no rule text changed.
- The plan and the built diff were each reviewed by a different model family (no findings).

- 2026-12-01, owner: rule 13 will ask for one independent review per batch of work, by a session that did not build it; a different model family only for changes that touch security, credentials or personal data, or when the owner asks. Every repository using Themis had written its own exception to "a different model reviewed the diff", so the rule as worded was followed nowhere. The rewording of RULES.md and the installer question ships as its own release; until then the text of rule 13 is unchanged.

- v3.6.2 (2026-12-02): rule 13 now reads as the owner decided on 2026-12-01 (an independent reviewer, a session that did not build it, reviews each batch; a different model family when the change touches security, credentials or personal data, or the owner asks), and rule 10 asks for a plan that is independently reviewed. The installer's third question now asks which other model family reviews security-sensitive changes and writes the line "Different-family reviewer (security, credentials, personal data)"; an existing "Second-model reviewer" line in an installed repository is the owner's and is left as it is. Rule text only: no checker behaviour and no limit changed, so installed repositories update with `install.py install`.
- 2026-12-04 · Documentation budget turned on in this repo's own themis.json (AGENTS.md 110 lines, README.md 110, RULES.md 80, total 300, dead local links refused). Martin's charge that day: scripted rules for every code repo. The caps are the way-of-working lead's proposal, a little above today's counts.

- v3.6.3 (2026-12-04): a branch or tag pushed for the first time is checked from where it left the default branch (`git merge-base` with `origin/<default>`), by the checker of that fork commit. This replaces the earlier decision that such a push has the empty tree as its base. Before, every old line of the repository was judged as new (false secret alarms and baseline failures on each new branch, seen in two repositories that day) and, with no base copy to take, the branch's own checker judged itself. The empty tree stays the base for the default branch's own first push, for a ref that shares no history with it, and when the default branch's name or ref cannot be read. Known and accepted: a new ref that points at a commit already in the default branch's history is not scanned again, so a key that history once held and later removed gives no alarm there (it is already published); and a fork commit older than the Themis install has no checker, so the branch's own copy is used, as before. The default branch's name is read from the event file by an isolated python (`-I`, so a `json.py` on the branch is never imported) and the pushed ref from `GITHUB_REF`, never pasted into the script. Workflow templates only: `themis.yml` updates with `install.py install`; an owner-owned `themis-gate.yml` is left alone and docs/install.md gives the hand edit. Owner's yes 2026-12-04.
- The v3.6.3 diff was reviewed by an independent Claude session and by Codex (another model family); both found the unisolated python import, fixed before release.
