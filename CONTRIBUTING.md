# Contributing

This repository obeys its own rules. The four checker files are installed
here, and a pre-commit hook runs the checker on every commit. The rules are
in [RULES.md](RULES.md); the layout is in [AGENTS.md](AGENTS.md).

Before sending a change, both of these must pass:

```
python3 -m unittest discover -s tests
python3 tools/themis.py check
```

`tools/themis.py`, `tools/themis_lang.py`, `tools/themis_scan.py`,
`tools/themis_gate.py` and the optional `tools/themis_review.py` are copied
byte for byte into every repository that installs Themis. `themis.py` must
never need `themis_review.py` to run `gate`: an older gate workflow copies only
the first four files. A behaviour change in any of them is an upgrade for all of
those repositories and needs a test in `tests/`. Each file stays under 800
lines and uses the standard library only: no network, no dependencies.

`install.py`, `install_plan.py` and `install_gate.py` run only in this
repository. They keep to the same limits: no file over 800 lines, no
function over 100.

Prefer small, focused changes, each batch reviewed by a session that did
not build it. Rule 10 in `RULES.md` says what counts as small; rule 13
says when the reviewer must be a different model family.

Security-relevant changes (the secret patterns, what `install.py` writes or
executes, the machine-level pointer text) need the care described in
[SECURITY.md](SECURITY.md). Say so in the pull request.
