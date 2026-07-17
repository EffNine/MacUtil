# MacUtilTUI

A terminal UI (Textual) for macOS system administration. Single Python process, no
backend/DB/ports. See `app.py` (the `MacUtilApp`), `screens/` (one screen per tab),
and `utils/` (subprocess wrapper + parsers). Dependencies are in `requirements.txt`.

## Cursor Cloud specific instructions

The dev environment (Python 3.12 `venv` at `venv/`, deps from `requirements.txt`) is
refreshed automatically by the startup update script. Activate it with
`source venv/bin/activate`.

- **This is a macOS-only app running on a Linux VM.** `python main.py` calls
  `MacUtilApp.check_macOS()`, which `sys.exit(1)` on non-Darwin — so `main.py` will not
  launch the UI here (this is correct, expected behavior).
- **To run/inspect the TUI on this Linux VM**, bypass the guard by launching the app
  directly (the guard lives only in `main.py`, not in the `App`):
  `python -c "import sys; sys.path.insert(0,'.'); from app import MacUtilApp; MacUtilApp().run()"`.
  Run it inside a real TTY (e.g. a `tmux` pane) since it's a full-screen TUI. `Ctrl+Q` quits.
- **On Linux, macOS-only CLI tools are absent** (`system_profiler`, `diskutil`,
  `networksetup`, `launchctl`, `softwareupdate`, `pmset`, `vm_stat`, `sysctl`,
  `fdesetup`, `spctl`, `csrutil`, `systemsetup`). `utils/system_calls.run_command`
  returns "Command not found" for these and the UI shows `N/A`. Only cross-platform
  commands (`df`, `uptime`, `ps`) return real data. Full functionality requires a real
  macOS host — do not treat missing macOS data as an environment bug.
- **Tab content does not render on modern Textual.** The tab screens are `Screen`
  subclasses composed inside `TabPane`; on Textual 8.x they lay out at 0×0, so the
  header/tabs/footer chrome and the splash screen render but tab panels appear empty.
  This is a codebase/Textual-version quirk (not fixable by dependency changes alone),
  so don't chase it as an environment problem. The underlying data pipeline still works
  (verifiable by querying a screen's `DataTable` rows via a Textual `Pilot`).
- **No test suite, linter config, or Makefile.** Use `python -m py_compile app.py main.py screens/*.py utils/*.py`
  for a compile check and `python -m pyflakes .` for basic linting (pyflakes is not a
  project dependency; install ad hoc if needed). Existing pyflakes output is only
  unused-import/style warnings.
